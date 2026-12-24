import type { ErrorCode, FlagType, Language, RiskLevel } from "./schema";

/** All wording lives here, so a person can review it without reading components. */

const en = {
  title: "Is this message a scam?",
  intro: "Paste an SMS or WhatsApp message. You'll see the warning signs and what to do next.",
  label: "Message",
  placeholder: "Akaun anda telah dibekukan. Sila klik…",
  privacy:
    "Phone, IC and account numbers are hidden before the AI reads the message. Leave out names and addresses. This app saves nothing, but Google may keep what its AI reads.",
  check: "Check message",
  checking: "Checking…",
  slow: "Still working. The first check of the day can take up to a minute.",
  again: "Check another message",
  acted: "I already paid or shared a code",
  actedTitle: "Act now",
  actedSteps: [
    "Call 997, the National Scam Response Centre. It's open 24 hours, and calling early gives the best chance of stopping the money.",
    "Call your bank on the number on the back of your card. Ask them to block your account and cards.",
    "Stop replying to the sender. Keep the messages and receipts as evidence.",
  ],
  call: "Call 997",
  back: "Back",
  score: "Risk score",
  todo: "What to do",
  why: "Why",
  verdict: {
    high: ["Very likely a scam", "Don't reply, click or pay."],
    medium: ["Be careful", "This message has warning signs. Check before you do anything."],
    low: ["No strong warning signs", "That doesn't prove it's safe. If you're unsure, check with the sender another way."],
  } satisfies Record<RiskLevel, [string, string]>,
  rulesOnly: "The AI wasn't available, so this used basic checks only. It may miss subtle scams.",
  errors: {
    INVALID_INPUT: "The message is empty or too long. Use up to 4,000 characters.",
    UNAVAILABLE: "The checker isn't available right now. Until it's back, treat the message as unsafe:",
  } satisfies Record<ErrorCode, string>,
};

const ms: typeof en = {
  title: "Adakah mesej ini penipuan?",
  intro: "Tampal mesej SMS atau WhatsApp. Anda akan nampak tanda amaran dan langkah seterusnya.",
  label: "Mesej",
  placeholder: "Akaun anda telah dibekukan. Sila klik…",
  privacy:
    "Nombor telefon, IC dan akaun disembunyikan sebelum AI membaca mesej. Jangan sertakan nama dan alamat. Aplikasi ini tidak menyimpan apa-apa, tetapi Google mungkin menyimpan apa yang dibaca oleh AInya.",
  check: "Semak mesej",
  checking: "Sedang menyemak…",
  slow: "Masih menyemak. Semakan pertama hari ini boleh mengambil masa hingga seminit.",
  again: "Semak mesej lain",
  acted: "Saya sudah bayar atau kongsi kod",
  actedTitle: "Bertindak sekarang",
  actedSteps: [
    "Telefon 997, Pusat Respons Scam Kebangsaan. Talian dibuka 24 jam, dan lebih awal anda menelefon, lebih baik peluang menyekat wang itu.",
    "Telefon bank anda menggunakan nombor di belakang kad. Minta mereka menyekat akaun dan kad anda.",
    "Berhenti membalas penghantar. Simpan mesej dan resit sebagai bukti.",
  ],
  call: "Telefon 997",
  back: "Kembali",
  score: "Skor risiko",
  todo: "Apa perlu dibuat",
  why: "Sebabnya",
  verdict: {
    high: ["Besar kemungkinan penipuan", "Jangan balas, klik atau bayar."],
    medium: ["Berhati-hati", "Mesej ini ada tanda amaran. Semak dahulu sebelum bertindak."],
    low: ["Tiada tanda amaran yang ketara", "Ini tidak membuktikan ia selamat. Jika ragu, hubungi penghantar melalui cara lain."],
  },
  rulesOnly: "AI tidak tersedia, jadi hanya semakan asas digunakan. Penipuan yang halus mungkin terlepas.",
  errors: {
    INVALID_INPUT: "Mesej kosong atau terlalu panjang. Had ialah 4,000 aksara.",
    UNAVAILABLE: "Penyemak tidak tersedia sekarang. Buat sementara waktu, anggap mesej ini tidak selamat:",
  },
};

export const copy: Record<Language, typeof en> = { en, ms };

type StepId = "link" | "secret" | "bank" | "mule" | "verify";

const STEPS: Record<StepId, Record<Language, string>> = {
  link: {
    en: "Don't open the link or install anything it offers.",
    ms: "Jangan buka pautan atau pasang apa-apa daripadanya.",
  },
  secret: {
    en: "Never share a TAC, OTP or password. Banks never ask for them.",
    ms: "Jangan kongsi TAC, OTP atau kata laluan. Bank tidak akan memintanya.",
  },
  bank: {
    en: "Worried about your account? Call your bank on the number on the back of your card, not one in the message.",
    ms: "Risau tentang akaun anda? Telefon bank menggunakan nombor di belakang kad, bukan nombor dalam mesej.",
  },
  mule: {
    en: "Before paying anyone, look up the account or phone number on Semak Mule. A clean result isn't proof.",
    ms: "Sebelum membayar sesiapa, semak nombor akaun atau telefon di Semak Mule. Tiada rekod bukan bukti ia selamat.",
  },
  verify: {
    en: "Contact the person or organisation yourself, using a number you already trust.",
    ms: "Hubungi sendiri orang atau organisasi itu melalui nombor yang anda percayai.",
  },
};

const STEP_FOR_FLAG: Record<FlagType, StepId> = {
  credential_request: "secret",
  suspicious_link: "link",
  urgency: "verify",
  impersonation: "verify",
  payment_request: "mule",
  too_good_to_be_true: "mule",
  threat: "bank",
  off_platform: "verify",
};

const ORDER: StepId[] = ["link", "secret", "bank", "mule", "verify"];

/** Advice is picked by code from a fixed list. The model never writes it. */
export function nextSteps(level: RiskLevel, flags: FlagType[], language: Language) {
  const wanted = new Set(flags.map((flag) => STEP_FOR_FLAG[flag]));
  if (level === "high") wanted.add("secret").add("verify");
  return ORDER.filter((id) => wanted.has(id)).map((id) => ({ id, text: STEPS[id][language] }));
}
