import { getApp, getApps, initializeApp, type FirebaseApp } from "firebase/app";

export type FirebaseConfig = {
  apiKey: string;
  authDomain: string;
  projectId: string;
};

export function firebaseApp(config: FirebaseConfig): FirebaseApp {
  if (getApps().length > 0) {
    return getApp();
  }
  return initializeApp(config);
}
