// Fausse API pour les vérifications dans le navigateur (SQUELETTE) : Playwright
// intercepte chaque appel à /api et y répond ici, sans backend. Les écrans se
// vérifient ainsi en CI, où le job de l'interface n'a pas de base de données ; le
// même parcours contre le vrai backend se vérifie à part, de bout en bout.
//
// Règles :
// - elle se comporte comme le vrai backend sur ce qui compte pour l'écran : pose
//   le cookie du jeton anti-falsification et le change à chaque connexion,
//   refuse sans jeton toute requête qui modifie (403), refuse une requête faite
//   au nom d'une autre personne que la session (en-tête `X-Expected-User`,
//   401), répond 401 sans session, 403 tant que le mot de passe est provisoire,
//   409 à une connexion depuis un navigateur déjà connecté, 404 pour une
//   adresse inconnue ;
// - l'interception vaut pour tout le contexte du navigateur (`context.route`) :
//   les onglets ouverts dans un même test partagent la même session, comme avec
//   le vrai backend ;
// - les réponses sont typées par les types générés de l'API
//   (src/api/generated/types.gen.ts) : un champ renommé dans l'API ne compile
//   plus ici ;
// - pannes programmées, adresse par adresse (`failures`, `fail`) : d'abord des
//   refus de session (401) alors que la personne reste connectée (une requête
//   partie avant une reconnexion faite ailleurs), puis des erreurs du serveur
//   (500), consommés un par un ;
// - réponses retenues (`held`, `hold`), jusqu'à ce que le test les laisse
//   partir (`release`) : de quoi vérifier une réponse dépassée par une demande
//   plus récente, une action lancée pendant un chargement, ou un état « en
//   cours ». Jeton, personne attendue et session se contrôlent à l'arrivée de
//   la demande, comme le backend ; la retenue vient après, et la réponse est
//   calculée à sa sortie. Une adresse dont la réponse doit refléter l'état à
//   l'arrivée (une lecture dépassée par une action) figure dans
//   `HELD_IN_BRANCH` : sa branche lit ses données, puis attend `waitIfHeld`,
//   puis consomme ses pannes (`failNext`) ;
// - données fictives uniquement, adresses email dans les domaines réservés aux
//   exemples (example.org, example.com, example.net).
//
// <à adapter : adresses de connexion du projet (ici celles d'une session Django
// classique), type de la personne connectée tiré des types générés, en-tête de
// la personne attendue et mot de passe provisoire (à retirer si le backend ne
// les a pas), et une branche du `switch` par adresse dont les écrans ont
// besoin, qui suit les règles du backend (rôle, version, 400 champ par champ).>
import type { BrowserContext, Page, Route } from "@playwright/test";

/** Personne connectée, telle que la renvoie l'API. À remplacer par le type
 * généré (par exemple `MeOut` de src/api/generated/types.gen.ts). */
export interface FakeUser {
  readonly id: string;
  readonly email: string;
  /** Mot de passe provisoire à changer : l'API refuse tout le reste (403). */
  readonly must_change_password: boolean;
}

/** Utilisatrice fictive, connectée par défaut après une connexion réussie. */
export const USER: FakeUser = {
  id: "00000000-0000-4000-8000-000000000001",
  email: "utilisatrice@example.org",
  must_change_password: false,
};

/** Refus d'une connexion depuis un navigateur déjà connecté (409). */
export const ALREADY_SIGNED_IN =
  "Vous êtes déjà connecté. Déconnectez-vous avant de changer de compte.";

/** Refus de l'API : code et message. */
export interface Refusal {
  readonly status: number;
  readonly detail: string;
}

/** Pannes programmées d'une adresse, consommées une par une : d'abord les
 * refus de session (401), puis les erreurs du serveur (500). */
export interface Failures {
  sessionRefusals?: number;
  failures?: number;
}

export interface FakeApiOptions {
  /** Personne connectée à l'ouverture ; `null` : personne. */
  readonly user: FakeUser | null;
  /** Refus de chaque connexion (401, 429...). */
  readonly loginRefusal?: Refusal;
  /** API injoignable au départ (serveur arrêté). */
  readonly unreachable?: boolean;
  /** Pannes programmées dès l'ouverture, par appel (« GET /api/... »). */
  readonly failures?: Readonly<Record<string, Failures>>;
  /** Appels (« GET /api/auth/me »...) dont les réponses sont retenues dès
   * l'ouverture, jusqu'à `release`. */
  readonly held?: readonly string[];
}

export interface FakeApi {
  /** Appels reçus, dans l'ordre : « POST /api/auth/login ». */
  readonly calls: string[];
  /** Rend l'API joignable de nouveau. */
  readonly reconnect: () => void;
  /** Termine la session côté serveur, comme une expiration. */
  readonly endSession: () => void;
  /** Rend provisoire le mot de passe de la personne connectée, sans fermer sa
   * session : toute autre adresse que celles du mot de passe répond 403. */
  readonly requirePasswordChange: () => void;
  /** Programme des pannes pour les demandes suivantes de `call`, à partir de
   * maintenant. */
  readonly fail: (call: string, failures: Failures) => void;
  /** Retient les réponses suivantes de `call`, jusqu'à `release(call)`. */
  readonly hold: (call: string) => void;
  /** Laisse partir les réponses retenues de `call`, et les suivantes. */
  readonly release: (call: string) => void;
}

/** Réponse retenue jusqu'à `open()`. */
interface Gate {
  readonly opened: Promise<void>;
  readonly open: () => void;
}

function gate(): Gate {
  let open: () => void = () => undefined;
  const opened = new Promise<void>((resolve) => {
    open = resolve;
  });
  return { opened, open };
}

/** Adresses publiques, sans session. */
const PUBLIC_CALLS = new Set(["GET /api/auth/csrf", "POST /api/auth/login"]);
/** Seules adresses permises avec un mot de passe provisoire. */
const PROVISIONAL_CALLS = new Set([
  "GET /api/auth/me",
  "POST /api/auth/password",
  "POST /api/auth/logout",
]);
/** Message du backend pour le mot de passe provisoire (à adapter). */
const MUST_CHANGE_PASSWORD = "Changement de mot de passe obligatoire";
/** Appels dont la branche du `switch` attend elle-même sa retenue
 * (`waitIfHeld`) et consomme ses pannes (`failNext`), après avoir lu ses
 * données : leur réponse reflète l'état à l'arrivée de la demande, pas à sa
 * sortie. Vide dans ce squelette. */
const HELD_IN_BRANCH = new Set<string>();

/** Pose (ou remplace) le cookie du jeton, lisible par l'interface, comme Django. */
async function setCsrfCookie(
  context: BrowserContext,
  url: string,
  token: string,
): Promise<void> {
  await context.addCookies([
    {
      name: "csrftoken",
      value: token,
      url: new URL("/", url).toString(),
      sameSite: "Strict",
    },
  ]);
}

async function refuse(route: Route, refusal: Refusal): Promise<void> {
  await route.fulfill({
    status: refusal.status,
    json: { detail: refusal.detail },
  });
}

/** Installe la fausse API sur le contexte de `page` : tous ses onglets. */
export async function fakeApi(
  page: Page,
  options: FakeApiOptions,
): Promise<FakeApi> {
  const context = page.context();
  let user = options.user;
  // Le jeton change à chaque connexion, comme avec Django.
  let tokenNumber = 1;
  const currentToken = (): string => `jeton-fictif-${String(tokenNumber)}`;
  let unreachable = options.unreachable ?? false;
  const calls: string[] = [];
  const failures = new Map<string, Failures>(
    Object.entries(options.failures ?? {}).map(([call, pending]) => [
      call,
      { ...pending },
    ]),
  );
  const gates = new Map<string, Gate>(
    (options.held ?? []).map((call) => [call, gate()]),
  );

  /** Attend que le test laisse partir la réponse de `call`, si elle est
   * retenue. */
  async function waitIfHeld(call: string): Promise<void> {
    await gates.get(call)?.opened;
  }

  /** Répond par la prochaine panne programmée pour `call`, s'il en reste
   * une : vrai si la demande a reçu sa réponse. */
  async function failNext(route: Route, call: string): Promise<boolean> {
    const pending = failures.get(call);
    if (pending === undefined) {
      return false;
    }
    if ((pending.sessionRefusals ?? 0) > 0) {
      pending.sessionRefusals = (pending.sessionRefusals ?? 0) - 1;
      await refuse(route, { status: 401, detail: "Unauthorized" });
      return true;
    }
    if ((pending.failures ?? 0) > 0) {
      pending.failures = (pending.failures ?? 0) - 1;
      await route.fulfill({ status: 500, body: "Server Error" });
      return true;
    }
    return false;
  }

  await context.route("**/api/**", async (route) => {
    const request = route.request();
    const { pathname } = new URL(request.url());
    const call = `${request.method()} ${pathname}`;
    calls.push(call);
    if (unreachable) {
      await route.abort("connectionrefused");
      return;
    }
    // Comme le backend : toute requête qui modifie exige le jeton.
    if (
      request.method() !== "GET" &&
      (await request.headerValue("x-csrftoken")) !== currentToken()
    ) {
      await refuse(route, { status: 403, detail: "CSRF check Failed" });
      return;
    }
    // Comme le backend : une requête faite au nom d'une autre personne que la
    // session (onglet resté sur la personne précédente) est refusée avant
    // toute action.
    const expected = await request.headerValue("x-expected-user");
    if (expected !== null && user !== null && expected !== user.id) {
      await refuse(route, {
        status: 401,
        detail: "Session d'une autre personne",
      });
      return;
    }
    // Session exigée, puis mot de passe à jour, contrôlés à l'arrivée comme la
    // personne attendue. « Qui suis-je » répond lui-même, à sa sortie.
    if (!PUBLIC_CALLS.has(call) && call !== "GET /api/auth/me") {
      if (user === null) {
        await refuse(route, { status: 401, detail: "Unauthorized" });
        return;
      }
      if (user.must_change_password && !PROVISIONAL_CALLS.has(call)) {
        await refuse(route, { status: 403, detail: MUST_CHANGE_PASSWORD });
        return;
      }
    }
    // Réponse retenue, puis pannes programmées ; une adresse de
    // `HELD_IN_BRANCH` le fait elle-même, après avoir lu ses données.
    if (!HELD_IN_BRANCH.has(call)) {
      await waitIfHeld(call);
      if (await failNext(route, call)) {
        return;
      }
    }
    switch (call) {
      case "GET /api/auth/csrf":
        await setCsrfCookie(context, request.url(), currentToken());
        await route.fulfill({ json: { csrf_token: currentToken() } });
        return;
      case "GET /api/auth/me":
        if (user === null) {
          await refuse(route, { status: 401, detail: "Unauthorized" });
        } else {
          await route.fulfill({ json: user });
        }
        return;
      case "POST /api/auth/login":
        if (options.loginRefusal !== undefined) {
          await refuse(route, options.loginRefusal);
          return;
        }
        if (user !== null) {
          // Ce navigateur a déjà une session.
          await refuse(route, { status: 409, detail: ALREADY_SIGNED_IN });
          return;
        }
        user = USER;
        tokenNumber += 1;
        await setCsrfCookie(context, request.url(), currentToken());
        await route.fulfill({ json: user });
        return;
      case "POST /api/auth/password":
        if (user !== null) {
          user = { ...user, must_change_password: false };
        }
        await route.fulfill({ status: 204 });
        return;
      case "POST /api/auth/logout":
        user = null;
        await route.fulfill({ status: 204 });
        return;
      default:
        await refuse(route, { status: 404, detail: "Not Found" });
    }
  });

  return {
    calls,
    reconnect: () => {
      unreachable = false;
    },
    endSession: () => {
      user = null;
    },
    requirePasswordChange: () => {
      if (user !== null) {
        user = { ...user, must_change_password: true };
      }
    },
    fail: (call: string, pending: Failures) => {
      failures.set(call, { ...pending });
    },
    hold: (call: string) => {
      // Une retenue encore fermée est gardée : la remplacer bloquerait pour
      // toujours les demandes qui l'attendent déjà.
      if (!gates.has(call)) {
        gates.set(call, gate());
      }
    },
    release: (call: string) => {
      gates.get(call)?.open();
      gates.delete(call);
    },
  };
}
