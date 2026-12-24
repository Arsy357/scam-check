const LINK = /\bhttps?:\/\/[^\s<>"']+|\b(?:[a-z0-9-]+\.)+(?:com|net|org|info|my|top|xyz|click|shop|site|online|app|vip|live|link|cc|me|ly|io|co|gl|gd|id|in|ru|cn|icu|buzz|store|club|pro|biz)\b(?:\/[^\s<>"']*)?/gi;

/** Up to three links from a message, without trailing punctuation or repeats. */
export function findLinks(message: string): string[] {
  const links = [...message.matchAll(LINK)].map(([link]) => link.replace(/[.,;:!?)\]]+$/, ""));
  return [...new Set(links)].slice(0, 3);
}
