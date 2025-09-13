/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_REDIS_HOST: string
  readonly VITE_DB_HOST: string
  readonly VITE_BACK_MSG_HOST: string
  readonly VITE_MONGO_API_HOST: string
  readonly VITE_BACK_AUTH_HOST: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}