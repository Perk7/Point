import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import { engilshAuth, russianAuth } from "./authDictionary";
import { engilshRegistration, russianRegistration } from "./registrationDictionary";
import { engilshMain, russianMain } from "./mainDictionary";

const resources = {
  en: {
    translation: { ...engilshAuth, ...engilshRegistration, ...engilshMain }
  },
  ru: {
    translation: { ...russianAuth, ...russianRegistration, ...russianMain }
  }
};

const { language } = JSON.parse(localStorage.getItem("auth-local") || '{"state": {"language": "en"}}').state

i18n
  .use(initReactI18next)
  .init({
    resources,
    lng: language || "en",

    interpolation: {
      escapeValue: false
    }
  });

  export default i18n;