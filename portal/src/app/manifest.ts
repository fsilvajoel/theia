import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Tehia",
    short_name: "Tehia",
    description: "Sua secretária no WhatsApp. Lembra junto, sem culpa.",
    lang: "pt-BR",
    start_url: "/",
    display: "standalone",
    theme_color: "#1E6F6A",
    background_color: "#F4EDE1",
    icons: [
      {
        src: "/icone-192.png",
        sizes: "192x192",
        type: "image/png",
      },
      {
        src: "/icone-512.png",
        sizes: "512x512",
        type: "image/png",
      },
    ],
  };
}
