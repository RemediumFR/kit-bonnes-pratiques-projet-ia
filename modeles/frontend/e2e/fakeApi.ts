// Fausse API pour les vérifications dans le navigateur (SQUELETTE) : Playwright
// intercepte chaque appel à /api et y répond ici, sans backend. Les écrans se
// vérifient ainsi en CI, où le job de l'interface n'a pas de base de données ; la
// même parcours contre le vrai backend se vérifie à part, de bout en bout.
//
// Règles :
// - elle se comporte comme le vrai backend sur ce qui compte pour l'écran : pose
//   le cookie du jeton anti-falsification et le change à chaque connexion,
//   refuse sans jeton toute requête qui modifie (403), répond 401 sans session,
//   404 pour une adresse inconnue ;
// - l'interception vaut pour tout le contexte du navigateur (`context.route`) :
//   les onglets ouverts dans un même test partagent la même session, comme avec
//   le vrai backend ;
// - les réponses sont typées par les types générés de l'API
//   (src/api/generated/types.gen.ts) : un champ renommé dans l'API ne compile
//   plus ici ;
// - données fictives uniquement, adresses email dans les domaines réservés aux
//   exemples (example.org, example.com, example.net).
//
// <à adapter : adresses de connexion du projet (ici celles d'une session Django
// classique), type de la personne connectée tiré des types générés, et une
// branche du `switch` par adresse dont les écrans ont besoin.>
import type { BrowserContext, Page, Route } from "@playwright/test";

/** Personne connectée, telle que la renvoie l'API. À remplacer par le type
 * généré (par exemple `MeOut` de src/api/generated/types.gen.ts). */
export interface FakeUser {
  readonly email: string;
}

/** Utilisatrice fictive, connectée par défaut après une connexion réussie. */
export const USER: FakeUser = { email: "utilisatrice@example.org" };

/** Refus de l'API : code et message. */
export interface Refusal {
  readonly status: number;
  readonly detail: string;
}

export interface FakeApiOptions {
  /** Personne connectée à l'ouverture ; `null` : personne. */
  readonly user: FakeUser | null;
  /** Refus de chaque connexion (401, 429...). */
  readonly loginRefusal?: Refusal;
  /** API injoignable au départ (serveur arrêté). */
  readonly unreachable?: boolean;
}

export interface FakeApi {
  /** Appels reçus, dans l'ordre : « POST /api/auth/login ». */
  readonly calls: string[];
  /** Rend l'API joignable de nouveau. */
  readonly reconnect: () => void;
  /** Termine la session côté serveur, comme une expiration. */
  readonly endSession: () => void;
}

/** Adresses publiques, sans session. */
const PUBLIC_CALLS = new Set(["GET /api/auth/csrf", "POST /api/auth/login"]);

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
    if (!PUBLIC_CALLS.has(call) && user === null) {
      await refuse(route, { status: 401, detail: "Unauthorized" });
      return;
    }
    switch (call) {
      case "GET /api/auth/csrf":
        await setCsrfCookie(context, request.url(), currentToken());
        await route.fulfill({ json: { csrf_token: currentToken() } });
        return;
      case "GET /api/auth/me":
        await route.fulfill({ json: user });
        return;
      case "POST /api/auth/login":
        if (options.loginRefusal !== undefined) {
          await refuse(route, options.loginRefusal);
          return;
        }
        user = USER;
        tokenNumber += 1;
        await setCsrfCookie(context, request.url(), currentToken());
        await route.fulfill({ json: user });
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
  };
}
