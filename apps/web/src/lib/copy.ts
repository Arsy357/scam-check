import type { ErrorCode, FindingType, Language, RiskLevel } from "./schema";

/** All wording lives here, so a person can review it without reading components. */

const en = {
  title: "Is this message a scam?",
  intro: "Paste it, or add a screenshot or file. Verglas checks it somewhere safe, so you never have to open it.",
  label: "Message",
  placeholder: "Akaun anda telah dibekukan. Sila klik…",
  privacy:
    "Phone, IC and account numbers are hidden before the AI reads the message. Leave out names and addresses. This app saves nothing, but Google may keep what its AI reads. Screenshots are sent as they are, so crop out personal details first.",
  add: "Add screenshot or file",
  check: "Check message",
  checking: "Checking…",
  slow: "Still working. The first check of the day can take up to a minute.",
  again: "Check something else",
  readBack: "This is what we read from your screenshot. Fix any mistakes, then check it.",
  links: "Links in this message",
  linksNote: "We open the page on a separate machine and show you a picture. The sender may be able to tell the link was opened.",
  open: "Look behind the link",
  opening: "Opening it somewhere safe…",
  linkTitle: "What's behind the link",
  picture: "Picture of the page. You can't click it.",
  notOpened: "We couldn't open the page, so this only judges the address. Scam pages often hide from checkers.",
  fileTitle: "File",
  fileNotSent: "We couldn't look inside this file, so this judges its name and type only.",
  highFile: ["Dangerous file", "Don't open or install it."],
  lowFile: ["Nothing harmful found", "That doesn't prove it's safe. Only open it if you were expecting it."],
  lowLink: ["No strong warning signs", "That doesn't prove it's safe. Don't type a password or TAC there."],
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
    INVALID_INPUT: "Add a message first, up to 4,000 characters.",
    UNAVAILABLE: "The checker isn't available right now. Until it's back, treat it as unsafe:",
    RATE_LIMITED: "That's a lot of checks. Wait a minute, then try again.",
    UNREADABLE_IMAGE: "We couldn't find a message in that picture. Try a clearer one, or paste the text.",
    BAD_LINK: "That isn't a normal web address, so we didn't open it. Don't open it yourself either.",
    IMAGE_OFF: "Screenshots can't be read right now. Paste the text instead.",
  } satisfies Record<ErrorCode, string>,
};

const ms: typeof en = {
  title: "Adakah mesej ini penipuan?",
  intro: "Tampal mesej, atau tambah tangkap layar atau fail. Verglas menyemaknya di tempat selamat, jadi anda tidak perlu membukanya.",
  label: "Mesej",
  placeholder: "Akaun anda telah dibekukan. Sila klik…",
  privacy:
    "Nombor telefon, IC dan akaun disembunyikan sebelum AI membaca mesej. Jangan sertakan nama dan alamat. Aplikasi ini tidak menyimpan apa-apa, tetapi Google mungkin menyimpan apa yang dibaca oleh AInya. Tangkap layar dihantar seadanya, jadi potong butiran peribadi dahulu.",
  add: "Tambah tangkap layar atau fail",
  check: "Semak mesej",
  checking: "Sedang menyemak…",
  slow: "Masih menyemak. Semakan pertama hari ini boleh mengambil masa hingga seminit.",
  again: "Semak yang lain",
  readBack: "Inilah teks yang kami baca daripada tangkap layar anda. Betulkan kesilapan, kemudian semak.",
  links: "Pautan dalam mesej ini",
  linksNote: "Kami membuka halaman itu di mesin berasingan dan menunjukkan gambarnya. Penghantar mungkin tahu pautan itu dibuka.",
  open: "Lihat di sebalik pautan",
  opening: "Sedang membuka di tempat selamat…",
  linkTitle: "Di sebalik pautan ini",
  picture: "Gambar halaman. Ia tidak boleh diklik.",
  notOpened: "Kami tidak dapat membuka halaman itu, jadi hanya alamatnya dinilai. Halaman penipu sering bersembunyi daripada penyemak.",
  fileTitle: "Fail",
  fileNotSent: "Kami tidak dapat melihat isi fail ini, jadi hanya nama dan jenisnya dinilai.",
  highFile: ["Fail berbahaya", "Jangan buka atau pasang fail ini."],
  lowFile: ["Tiada bahaya ditemui", "Ini tidak membuktikan ia selamat. Buka hanya jika anda memang menunggunya."],
  lowLink: ["Tiada tanda amaran yang ketara", "Ini tidak membuktikan ia selamat. Jangan taip kata laluan atau TAC di situ."],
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
    INVALID_INPUT: "Masukkan mesej dahulu, sehingga 4,000 aksara.",
    UNAVAILABLE: "Penyemak tidak tersedia sekarang. Buat sementara waktu, anggap ia tidak selamat:",
    RATE_LIMITED: "Terlalu banyak semakan. Tunggu seminit, kemudian cuba lagi.",
    UNREADABLE_IMAGE: "Kami tidak menemui mesej dalam gambar itu. Cuba gambar yang lebih jelas, atau tampal teksnya.",
    BAD_LINK: "Itu bukan alamat web biasa, jadi kami tidak membukanya. Anda pun jangan buka.",
    IMAGE_OFF: "Tangkap layar tidak dapat dibaca sekarang. Tampal teksnya.",
  },
};

export const copy: Record<Language, typeof en> = { en, ms };

type StepId = "link" | "file" | "secret" | "bank" | "mule" | "verify";

const STEPS: Record<StepId, Record<Language, string>> = {
  link: {
    en: "Don't open the link or install anything it offers.",
    ms: "Jangan buka pautan atau pasang apa-apa daripadanya.",
  },
  file: {
    en: "Don't open or install the file. If you already installed it, turn on flight mode and call your bank from another phone.",
    ms: "Jangan buka atau pasang fail ini. Jika sudah dipasang, hidupkan mod penerbangan dan telefon bank anda menggunakan telefon lain.",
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

const STEP_FOR_FLAG: Record<FindingType, StepId> = {
  credential_request: "secret",
  suspicious_link: "link",
  urgency: "verify",
  impersonation: "verify",
  payment_request: "mule",
  too_good_to_be_true: "mule",
  threat: "bank",
  off_platform: "verify",
  app_file: "file",
  fake_login_page: "link",
  asks_secret: "secret",
  asks_login: "link",
  app_download: "file",
  dangerous_file: "file",
  disguised_file: "file",
  reads_messages: "file",
  hidden_risk: "file",
  locked_file: "file",
  archive_bomb: "file",
  unchecked_file: "verify",
  known_malware: "file",
};

const ORDER: StepId[] = ["file", "link", "secret", "bank", "mule", "verify"];

/** Advice is picked by code from a fixed list. The model never writes it. */
export function nextSteps(level: RiskLevel, flags: FindingType[], language: Language) {
  const wanted = new Set(flags.map((flag) => STEP_FOR_FLAG[flag]));
  if (level === "high") wanted.add("secret").add("verify");
  return ORDER.filter((id) => wanted.has(id)).map((id) => ({ id, text: STEPS[id][language] }));
}
