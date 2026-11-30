import { spawnSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { mkdir } from "node:fs/promises";
import { createRequire } from "node:module";
import { resolve, join } from "node:path";
import { setTimeout as pause } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const require = createRequire(
  new URL("../frontend/package.json", import.meta.url),
);
const { chromium } = require("playwright");
const repository = fileURLToPath(new URL("../", import.meta.url));
const exportOnly = process.argv[2] === "--export";
const output = resolve(
  process.argv[exportOnly ? 3 : 2] ?? join(repository, ".local", "demo"),
);
if (exportOnly) {
  exportVideo();
  process.exit(0);
}
const origin = "http://localhost:8080";
const viewport = { width: 1440, height: 900 };
const workspaceName = "Northline Studio";
const collectionName = "Campaign Library";
const cover = "Campaign Cover.png";
const suffix = randomUUID().replaceAll("-", "").slice(0, 6);

await mkdir(output, { recursive: true });
const browser = await chromium.launch();
const contextOptions = { viewport, colorScheme: "light", locale: "en-US" };

function exportVideo() {
  const sources = [
    { file: "intro.png", seconds: 6 },
    { file: "01-upload.webm" },
    { file: "transition.png", seconds: 5 },
    { file: "02-search-activity.webm" },
    { file: "outro.png", seconds: 7 },
  ];
  const inputs = sources.flatMap(({ file, seconds }) => [
    ...(seconds
      ? ["-loop", "1", "-framerate", "30", "-t", String(seconds)]
      : []),
    "-i",
    file,
  ]);
  const normalize = sources.map(
    (_, index) =>
      `[${index}:v]fps=30,setsar=1,format=yuv420p,setpts=PTS-STARTPTS[v${index}]`,
  );
  const tracks = sources.map((_, index) => `[v${index}]`).join("");
  const filter = [
    ...normalize,
    tracks + `concat=n=${sources.length}:v=1:a=0[video]`,
  ].join(";");
  const { status, error } = spawnSync(
    "ffmpeg",
    [
      "-hide_banner",
      "-loglevel",
      "error",
      "-y",
      ...inputs,
      "-filter_complex_threads",
      "2",
      "-filter_complex",
      filter,
      "-map",
      "[video]",
      "-c:v",
      "libx264",
      "-threads",
      "2",
      "-preset",
      "fast",
      "-crf",
      "21",
      "-movflags",
      "+faststart",
      "assetflow-demo.mp4",
    ],
    { cwd: output, stdio: "inherit" },
  );
  if (error) throw error;
  if (status !== 0) throw new Error(`FFmpeg failed with exit code ${status}`);
  console.log(`Rendered ${join(output, "assetflow-demo.mp4")}`);
}

async function prepareAssets() {
  const page = await browser.newPage({ viewport: { width: 980, height: 740 } });
  try {
    const designs = [
      {
        file: cover,
        label: "NORTHLINE STUDIO / CAMPAIGN 01",
        title: "Out of<br>office.",
        note: "The field collection",
        background: "#182b35",
        ink: "#f5e8c6",
        accent: "#fc9164",
        field: "#255564",
      },
      {
        file: "Brand Palette.png",
        label: "NORTHLINE STUDIO / IDENTITY",
        title: "Earth<br>tones.",
        note: "Visual direction",
        background: "#2c1f3a",
        ink: "#f5e0cb",
        accent: "#da9fc8",
        field: "#65426b",
      },
      {
        file: "Field Notes.png",
        label: "NORTHLINE STUDIO / FIELD NOTES",
        title: "Take the<br>long way.",
        note: "Creative references",
        background: "#132e23",
        ink: "#f9edc9",
        accent: "#e9c665",
        field: "#3d6047",
      },
    ];
    for (const design of designs) {
      await page.setContent(
        '<style>*{box-sizing:border-box}body{margin:0;font:22px "Segoe UI",sans-serif}' +
          ".art{height:100vh;padding:54px 64px;position:relative;overflow:hidden}" +
          ".shape{position:absolute;width:570px;height:570px;right:-65px;top:80px;border-radius:49%;isolation:isolate}" +
          '.shape::after{content:"";position:absolute;inset:23px;border:1px solid currentColor;border-radius:inherit;opacity:.5}' +
          '.shape::before{content:"";position:absolute;inset:70px;border:1px solid currentColor;border-radius:inherit;opacity:.3}' +
          "header,footer{position:relative;font-size:17px;font-weight:650;letter-spacing:.18em}" +
          "h1{position:relative;margin:118px 0 42px;font:700 140px/.84 Georgia,serif;letter-spacing:-.08em}" +
          "</style>" +
          '<main class="art" style="background:' +
          design.background +
          ";color:" +
          design.ink +
          '">' +
          '<div class="shape" style="background:radial-gradient(circle at 50% 35%,' +
          design.accent +
          " 0 20%," +
          design.field +
          " 21% 56%," +
          design.background +
          ' 79%)"></div>' +
          "<header>" +
          design.label +
          "</header><h1>" +
          design.title +
          "</h1><footer>" +
          design.note +
          "</footer></main>",
      );
      await page.screenshot({ path: join(output, design.file) });
    }
  } finally {
    await page.close();
  }
}

async function prepareTitles() {
  const page = await browser.newPage({ viewport });
  try {
    const slides = [
      {
        file: "intro.png",
        eyebrow: "PORTFOLIO DEMO",
        title: "AssetFlow",
        detail: "A media library for teams",
        footer: "Shared collections / Scoped access / Background previews",
      },
      {
        file: "transition.png",
        eyebrow: "WORKSPACE OWNER",
        title: "Find the asset.<br>Review the activity.",
        detail: "Search the collection, then open its workspace journal.",
        footer: "Northline Studio / Campaign Library",
      },
      {
        file: "outro.png",
        eyebrow: "PROJECT REPOSITORY",
        title: "Explore AssetFlow",
        detail: "Architecture, test reports, and two engineering case studies.",
        footer: "github.com/ANovelForStudy/AssetFlow",
      },
    ];
    for (const slide of slides) {
      await page.setContent(
        '<style>*{box-sizing:border-box}body{margin:0;font:24px "Segoe UI",sans-serif;color:#f8fafc;background:#101526}' +
          "main{height:100vh;padding:96px 120px;background:radial-gradient(ellipse at 109% -12%,#39378a 0%,#101526 61%);display:flex;flex-direction:column;justify-content:space-between}" +
          "header,footer{font-weight:600;letter-spacing:.14em;color:#acb0f3;font-size:19px}" +
          "h1{font-size:92px;line-height:1.04;letter-spacing:-.055em;margin:19px 0 25px}" +
          "p{font-size:31px;color:#cbd5e1;margin:0}div{border-left:5px solid #a5b4fc;padding-left:28px}</style>" +
          "<main><header>" +
          slide.eyebrow +
          "</header><div><h1>" +
          slide.title +
          "</h1><p>" +
          slide.detail +
          "</p></div><footer>" +
          slide.footer +
          "</footer></main>",
      );
      await page.screenshot({ path: join(output, slide.file) });
    }
  } finally {
    await page.close();
  }
}

async function registerAccount(label) {
  const context = await browser.newContext(contextOptions);
  const page = await context.newPage();
  const username = "northline_" + label + "_" + suffix;
  await page.goto(origin + "/login");
  await page.getByRole("button", { name: /Create an account/ }).click();
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Email address").fill(username + "@example.com");
  await page.getByLabel("Password").fill("Demo-only-" + randomUUID());
  await page.getByRole("button", { name: "Create workspace account" }).click();
  await page
    .getByRole("heading", { name: /Asset library/ })
    .waitFor({ timeout: 35000 });
  return { context, page, username };
}

async function upload(page, filenames, paced = false) {
  await page.getByRole("button", { name: "Upload files" }).click();
  const title = page.getByRole("heading", { name: "Upload assets" });
  await title.waitFor();
  if (paced) await pause(2700);
  await page
    .locator('input[type="file"]')
    .setInputFiles(filenames.map((file) => join(output, file)));
  if (paced) await pause(2700);
  const submit = page.getByRole("button", { name: "Add to library" });
  await submit.click();
  await title.waitFor({ state: "hidden", timeout: 35000 });
}

async function completeCard(page, filename) {
  const card = page.getByRole("link", {
    name: new RegExp(filename.replace(".", "\\."), "i"),
  });
  await card.getByText("READY", { exact: true }).waitFor({ timeout: 45000 });
  const image = card.locator("img");
  await image.waitFor();
  await image.evaluate((node) => node.decode());
  return card;
}

async function record(filename, state, run) {
  const context = await browser.newContext({
    ...contextOptions,
    storageState: state,
    recordVideo: { dir: output, size: viewport },
  });
  const page = await context.newPage();
  const video = page.video();
  try {
    await run(page);
  } catch (error) {
    await page
      .screenshot({
        path: join(output, filename.replace(".webm", "-debug.png")),
      })
      .catch(() => undefined);
    throw error;
  } finally {
    await context.close();
  }
  await video.saveAs(join(output, filename));
}

try {
  await prepareAssets();
  await prepareTitles();
  console.log("Preparing the workspace and role-separated demo accounts.");
  const owner = await registerAccount("owner");
  const editor = await registerAccount("editor");
  await owner.page.goto(origin + "/workspaces");
  await owner.page
    .getByRole("textbox", { name: "Create workspace" })
    .fill(workspaceName);
  await owner.page
    .getByRole("button", { name: "Create workspace", exact: true })
    .click();
  await owner.page
    .getByRole("textbox", { name: "Create collection" })
    .fill(collectionName);
  await owner.page
    .getByRole("button", { name: "Create collection", exact: true })
    .click();
  const collection = owner.page.getByRole("link", {
    name: new RegExp(collectionName),
  });
  await collection.waitFor();
  const path = await collection.getAttribute("href");
  if (!path) throw new Error("Missing collection URL");
  const workspaceId = new URL(path, origin).searchParams.get("workspace");
  if (!workspaceId) throw new Error("Missing workspace ID");
  await owner.page
    .getByRole("combobox", { name: "Invitation role" })
    .selectOption("editor");
  await owner.page.getByRole("button", { name: "Create invitation" }).click();
  const invitation = owner.page.getByRole("textbox", {
    name: "Invitation link",
  });
  await invitation.waitFor();
  await editor.page.goto(await invitation.inputValue());
  await editor.page.getByRole("button", { name: "Accept invitation" }).click();
  await editor.page
    .getByRole("link", { name: new RegExp(collectionName) })
    .click();
  await editor.page.getByRole("heading", { name: collectionName }).waitFor();
  await upload(editor.page, ["Brand Palette.png", "Field Notes.png"]);
  await completeCard(editor.page, "Brand Palette.png");
  await completeCard(editor.page, "Field Notes.png");
  const editorState = await editor.context.storageState();
  const ownerState = await owner.context.storageState();
  await editor.context.close();
  await owner.context.close();

  console.log("Recording the editor upload and generated preview.");
  await record("01-upload.webm", editorState, async (page) => {
    await page.goto(origin + path);
    await page.getByRole("heading", { name: collectionName }).waitFor();
    await completeCard(page, "Brand Palette.png");
    await pause(4200);
    await upload(page, [cover], true);
    const card = await completeCard(page, cover);
    await pause(4600);
    await page.screenshot({ path: join(output, "collection.png") });
    await card.click();
    await page.getByRole("heading", { name: cover }).waitFor();
    await page.getByRole("button", { name: "Download original" }).waitFor();
    await page.locator("main img").first().waitFor();
    await pause(6200);
  });
  console.log(
    "Recording search and activity, using the workspace owner account.",
  );
  await record("02-search-activity.webm", ownerState, async (page) => {
    await page.goto(origin + path);
    await page.getByRole("heading", { name: collectionName }).waitFor();
    await completeCard(page, cover);
    await pause(3400);
    const search = page.getByRole("textbox", { name: "Search collection" });
    await search.pressSequentially("Campaign", { delay: 170 });
    await page
      .getByRole("link", { name: /Brand Palette/ })
      .waitFor({ state: "hidden", timeout: 25000 });
    await completeCard(page, cover);
    await pause(5900);
    await page
      .getByRole("link", { name: /Team workspace/, exact: false })
      .filter({ hasText: "←" })
      .click();
    await page.getByRole("button", { name: /^activity$/i }).click();
    await page
      .getByRole("heading", { name: "Activity", exact: true })
      .waitFor();
    const events = page
      .locator("label")
      .filter({ hasText: "Event" })
      .locator("select");
    await events.selectOption("asset.uploaded");
    const actors = page
      .locator("label")
      .filter({ hasText: "Actor" })
      .locator("select");
    await actors.selectOption({ label: editor.username });
    const row = page.getByRole("listitem").filter({ hasText: cover });
    await row.getByText("Uploaded asset", { exact: true }).waitFor();
    await row.getByRole("button", { name: editor.username }).waitFor();
    await pause(7700);
  });
  console.log("Both verified clips were recorded.");
  exportVideo();
} finally {
  await browser.close();
}
