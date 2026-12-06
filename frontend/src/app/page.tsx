"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function RootPage() {
  const router = useRouter();
  useEffect(() => {
    const hasToken = window.localStorage.getItem("aegis_access_token");
    router.replace(hasToken ? "/executive" : "/login");
  }, [router]);
  return null;
}
