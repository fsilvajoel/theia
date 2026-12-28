import type { Metadata } from "next";
import { Suspense } from "react";

import { RoomScreen } from "@/components/sala/room-screen";

export const metadata: Metadata = { title: "Bora junto · Tehia" };

export default function RoomPage() {
  return (
    <Suspense>
      <RoomScreen />
    </Suspense>
  );
}
