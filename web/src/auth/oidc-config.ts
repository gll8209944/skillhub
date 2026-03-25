import { UserManager, WebStorageStateStore } from "oidc-client-ts";
import { installInsecureContextPkceShim } from "./insecure-context-pkce-shim";

installInsecureContextPkceShim();

const KEYCLOAK_URL =
  import.meta.env.VITE_KEYCLOAK_URL || "http://localhost:28080";
const REALM = "skillhub";
const CLIENT_ID = "skillhub-web";

/** 供错误提示等使用 */
export const keycloakPublicBase = KEYCLOAK_URL.replace(/\/$/, "");

function keycloakRealmMetadata(baseUrl: string, realm: string) {
  const base = baseUrl.replace(/\/$/, "");
  const issuer = `${base}/realms/${realm}`;
  return {
    issuer,
    authorization_endpoint: `${issuer}/protocol/openid-connect/auth`,
    token_endpoint: `${issuer}/protocol/openid-connect/token`,
    userinfo_endpoint: `${issuer}/protocol/openid-connect/userinfo`,
    jwks_uri: `${issuer}/protocol/openid-connect/certs`,
    end_session_endpoint: `${issuer}/protocol/openid-connect/logout`,
    revocation_endpoint: `${issuer}/protocol/openid-connect/revoke`,
  };
}

const userStore = new WebStorageStateStore({ store: window.localStorage });

export const oidcConfig = {
  authority: `${KEYCLOAK_URL}/realms/${REALM}`,
  // 显式 metadata，避免首次点击 LOGIN 时拉 .well-known 卡住导致 signinRedirect 永不 resolve
  metadata: keycloakRealmMetadata(KEYCLOAK_URL, REALM),
  client_id: CLIENT_ID,
  redirect_uri: `${window.location.origin}/`,
  post_logout_redirect_uri: `${window.location.origin}/`,
  response_type: "code",
  scope: "openid profile email",
  // Keycloak 24+ 对公共客户端强制 PKCE；公网 HTTP 无原生 subtle，由 insecure-context-pkce-shim 注入 SHA-256 digest。
  disablePKCE: false,
  automaticSilentRenew: true,
  userStore,
};

export const userManager = new UserManager(oidcConfig);

const SIGNIN_REDIRECT_TIMEOUT_MS = 30_000;

/**
 * 带超时的登录跳转；超时时 reject，避免 UI 上 loading 无限转圈。
 */
export function signInRedirectWithTimeout(
  ms: number = SIGNIN_REDIRECT_TIMEOUT_MS,
): Promise<void> {
  /** DOM 定时器句柄；显式用 number，避免与 NodeJS.Timeout 混用导致 tsc 报错 */
  let tid: number | undefined;
  const timeout = new Promise<never>((_, reject) => {
    tid = window.setTimeout(() => {
      reject(
        new Error(
          `连接认证服务超时（>${ms / 1000}s）。请确认可访问 ${keycloakPublicBase}/realms/${REALM}/.well-known/openid-configuration`,
        ),
      );
    }, ms);
  });
  const redirect = userManager.signinRedirect().finally(() => {
    if (tid !== undefined) window.clearTimeout(tid);
  });
  return Promise.race([redirect, timeout]);
}

export async function getAccessToken(): Promise<string | null> {
  const user = await userManager.getUser();
  return user?.access_token ?? null;
}
