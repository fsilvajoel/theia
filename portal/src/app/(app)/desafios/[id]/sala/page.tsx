import { Suspense } from "react";

import { RoomScreen } from "@/components/sala/room-screen";

export default function RoomPage() {
  return (
    <Suspense>
      <RoomScreen />
    </Suspense>
  );
}
