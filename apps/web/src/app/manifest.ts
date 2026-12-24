import type { MetadataRoute } from "next";

/** Makes the site installable, and adds it to Android's Share menu once installed. */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Verglas",
    short_name: "Verglas",
    description: "Check a suspicious message, link or file without opening it.",
    start_url: "/",
    display: "standalone",
    background_color: "#fafafa",
    theme_color: "#fafafa",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
    share_target: {
      action: "/share",
      method: "POST",
      enctype: "multipart/form-data",
      params: { title: "title", text: "text", url: "url", files: [{ name: "file", accept: ["*/*"] }] },
    },
  };
}
