/**
 * Browser-native file input helpers — replaces Tauri native dialog wrappers.
 *
 * Flow for video/subtitle:
 *   1. A hidden <input type="file"> is created and clicked.
 *   2. The selected file is uploaded to FastAPI via multipart POST.
 *   3. The server-side saved path is returned so the existing
 *      /api/videos/import and /api/subtitles/import flows continue unchanged.
 */

import apiClient from "@/lib/api";

// ── Internal helpers ──────────────────────────────────────────────────────────

function createFileInput(accept: string): HTMLInputElement {
  const input = document.createElement("input");
  input.type = "file";
  input.accept = accept;
  input.style.cssText = "position:fixed;top:-9999px;left:-9999px;opacity:0;";
  document.body.appendChild(input);
  return input;
}

/**
 * Open a file picker and resolve with the picked File, or null if cancelled.
 * Uses window focus as a cancellation signal (works in all modern browsers).
 */
function pickFile(input: HTMLInputElement): Promise<File | null> {
  return new Promise((resolve) => {
    let settled = false;

    const settle = (value: File | null) => {
      if (settled) return;
      settled = true;
      window.removeEventListener("focus", onFocus);
      input.remove();
      resolve(value);
    };

    const onFocus = () => {
      // Give the change event a chance to fire first
      setTimeout(() => settle(null), 400);
    };

    input.addEventListener("change", () => {
      settle(input.files?.[0] ?? null);
    });

    window.addEventListener("focus", onFocus, { once: true });
    input.click();
  });
}

// ── Public API ────────────────────────────────────────────────────────────────

/**
 * Open the browser file picker for video files.
 * Uploads the selected file to the backend and returns the server-side path,
 * which can then be passed to POST /api/videos/import.
 * Returns null if the user cancels or the upload fails.
 */
export async function openVideoFile(): Promise<string | null> {
  const input = createFileInput("video/*");
  const file = await pickFile(input);
  if (!file) return null;

  const formData = new FormData();
  formData.append("file", file);

  try {
    const { data } = await apiClient.post<{ file_path: string }>(
      "/api/videos/upload",
      formData,
    );
    return data.file_path;
  } catch {
    return null;
  }
}

/**
 * Open the browser file picker for subtitle files (.srt, .vtt, .ass).
 * Uploads the file and returns the server-side path.
 * Returns null if the user cancels or the upload fails.
 */
export async function openSubtitleFile(): Promise<string | null> {
  const input = createFileInput(".srt,.vtt,.ass");
  const file = await pickFile(input);
  if (!file) return null;

  const formData = new FormData();
  formData.append("file", file);

  try {
    const { data } = await apiClient.post<{ file_path: string }>(
      "/api/subtitles/upload",
      formData,
    );
    return data.file_path;
  } catch {
    return null;
  }
}

/**
 * Directory selection is not available in the browser.
 * Storage location is configured server-side (Settings → Storage).
 */
export function selectDirectory(): Promise<string | null> {
  alert("Di versi web, folder penyimpanan dikonfigurasi di Settings → Storage.");
  return Promise.resolve(null);
}
