/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_KEYCLOAK_URL: string;
  readonly VITE_API_BASE_URL: string;
  readonly VITE_PYPI_INDEX_URL: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
