<template>
  <div>
    <h1 class="text-2xl font-semibold text-slate-900">Upload resumes</h1>
    <p class="mt-1 text-sm text-slate-500">PDF or DOCX — processed with Gemini</p>
    <div class="mt-4 max-w-md">
      <label class="block text-xs font-medium text-slate-600">Position applied for (optional)</label>
      <input
        v-model="positionApply"
        type="text"
        class="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
        placeholder="e.g. Senior Software Engineer"
        :disabled="uploading"
      />
      <p class="mt-1 text-xs text-slate-500">Saved on the candidate record; shown in the candidate list.</p>
    </div>
    <div class="mt-4 max-w-md">
      <label class="block text-xs font-medium text-slate-600">IC (optional)</label>
      <input
        v-model="icInput"
        type="text"
        class="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
        placeholder="e.g. NRIC / MyKad"
        :disabled="uploading"
        autocomplete="off"
        inputmode="numeric"
        maxlength="12"
      />
      <p class="mt-1 text-xs text-slate-500">Optional, but if provided it must be exactly 12 digits.</p>
      <p v-if="icError" class="mt-1 text-xs text-red-600">{{ icError }}</p>
    </div>
    <div
      class="mt-6 rounded-lg border-2 border-dashed border-slate-300 bg-slate-50/50 p-8 text-center"
      :class="{ 'pointer-events-none opacity-50': uploading }"
      @dragover.prevent
      @drop="onDrop"
    >
      <p class="text-sm text-slate-600">Drag files here or</p>
      <label
        class="mt-2 inline-block cursor-pointer rounded-md bg-indigo-600 px-4 py-2 text-sm text-white"
      >
        Choose files
        <input
          type="file"
          class="hidden"
          accept=".pdf,.docx"
          multiple
          :disabled="uploading"
          @change="onFile"
        />
      </label>
    </div>
    <h2 class="mt-6 text-sm font-medium text-slate-700">Bulk upload (multiple files)</h2>
    <label
      class="mt-2 inline-block cursor-pointer text-sm text-indigo-600 hover:underline"
      :class="{ 'pointer-events-none opacity-50': uploading }"
    >
      Select several files
      <input
        type="file"
        class="hidden"
        accept=".pdf,.docx"
        multiple
        :disabled="uploading"
        @change="onBulk"
      />
    </label>
    <div v-if="selectedFiles.length" class="mt-4 rounded-md border border-slate-200 bg-white p-3">
      <p class="text-sm font-medium text-slate-700">
        {{ selectedFiles.length }} file{{ selectedFiles.length > 1 ? "s" : "" }} selected
      </p>
      <p class="mt-1 text-xs text-slate-500 truncate">
        {{ selectedFiles.map((f) => f.name).join(", ") }}
      </p>
      <div class="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          class="rounded-md bg-indigo-600 px-3 py-1.5 text-sm text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          :disabled="uploading"
          @click="triggerUpload"
        >
          Upload selected
        </button>
        <button
          type="button"
          class="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
          :disabled="uploading"
          @click="clearSelection"
        >
          Clear
        </button>
      </div>
    </div>

    <!-- Loading progress -->
    <div
      v-if="uploading"
      class="mt-6 rounded-lg border border-indigo-200 bg-indigo-50 p-4"
    >
      <div class="flex items-start gap-3">
        <svg
          class="mt-0.5 h-4 w-4 shrink-0 animate-spin text-indigo-600"
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
        >
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
        <div class="min-w-0 flex-1">
          <p class="text-sm font-medium text-indigo-900">{{ uploadStage }}</p>
          <p
            v-if="uploadingNames"
            class="mt-0.5 truncate text-xs text-indigo-600"
          >{{ uploadingNames }}</p>
        </div>
      </div>
      <div class="relative mt-3 h-1.5 w-full overflow-hidden rounded-full bg-indigo-100">
        <div class="progress-stripe absolute h-full w-1/3 rounded-full bg-indigo-500" />
      </div>
    </div>

    <p
      v-if="msg"
      class="mt-4 text-sm text-slate-700"
      >{{ msg }}</p
    >
    <p
      v-if="err"
      class="mt-2 text-sm text-red-600"
      >{{ err }}</p
    >
  </div>
</template>

<script setup lang="ts">
const { upload, uploadBulk } = useApi();
const positionApply = ref("");
const icInput = ref("");
const msg = ref("");
const err = ref("");
const icError = ref("");
const uploading = ref(false);
const selectedFiles = ref<File[]>([]);
const uploadStage = ref("");
const uploadingNames = ref("");
let stageTimer: ReturnType<typeof setTimeout> | null = null;

function beginUpload(label: string) {
  uploading.value = true;
  uploadStage.value = "Uploading…";
  uploadingNames.value = label;
  msg.value = "";
  err.value = "";
  stageTimer = setTimeout(() => {
    uploadStage.value = "Parsing with AI…";
  }, 1200);
}

function endUpload() {
  if (stageTimer) {
    clearTimeout(stageTimer);
    stageTimer = null;
  }
  uploading.value = false;
  uploadStage.value = "";
  uploadingNames.value = "";
}

function onFile(e: Event) {
  const t = e.target as HTMLInputElement;
  if (t.files?.length) {
    selectedFiles.value = Array.from(t.files);
    msg.value = `${selectedFiles.value.length} file${selectedFiles.value.length > 1 ? "s" : ""} selected. Click "Upload selected" to continue.`;
    err.value = "";
  }
  t.value = "";
}

function onDrop(e: DragEvent) {
  e.preventDefault();
  if (e.dataTransfer?.files?.length) {
    selectedFiles.value = Array.from(e.dataTransfer.files);
    msg.value = `${selectedFiles.value.length} file${selectedFiles.value.length > 1 ? "s" : ""} selected. Click "Upload selected" to continue.`;
    err.value = "";
  }
}

function onBulk(e: Event) {
  const t = e.target as HTMLInputElement;
  if (t.files?.length) {
    selectedFiles.value = Array.from(t.files);
    msg.value = `${selectedFiles.value.length} file${selectedFiles.value.length > 1 ? "s" : ""} selected. Click "Upload selected" to continue.`;
    err.value = "";
  }
  t.value = "";
}

function clearSelection() {
  selectedFiles.value = [];
}

async function triggerUpload() {
  if (!selectedFiles.value.length) {
    err.value = "Please select at least one file first.";
    return;
  }
  const files = [...selectedFiles.value];
  if (files.length === 1) {
    await single(files[0]);
  } else {
    await bulk(files);
  }
}

type UploadResult = {
  id: number;
  status: string;
  full_name?: string;
  raw_text?: string;
};

function parseFailureHint(res: UploadResult): string {
  const t = (res.raw_text ?? "").trim();
  if (!t) {
    return "No text could be extracted from this file (common with scanned or image-only PDFs). Use a text-based PDF or DOCX, or re-export the resume with text embedded.";
  }
  return "File was read but structured parsing did not complete (check GEMINI_API_KEY, billing/quota, or try again). You can open the candidate from the list to see status.";
}

function validatedIcOrNull(): string | null {
  const trimmed = icInput.value.trim();
  icError.value = "";
  if (!trimmed) {
    return null;
  }
  if (!/^\d{12}$/.test(trimmed)) {
    const msg = "IC must be exactly 12 digits (numbers only).";
    icError.value = msg;
    err.value = msg;
    return null;
  }
  return trimmed;
}

async function single(file: File) {
  err.value = "";
  const ic = validatedIcOrNull();
  if (icInput.value.trim() && ic === null) {
    return;
  }
  beginUpload(file.name);
  const fd = new FormData();
  fd.append("file", file);
  if (positionApply.value.trim()) {
    fd.append("position", positionApply.value.trim());
  }
  if (ic) {
    fd.append("ic", ic);
  }
  try {
    const res = (await upload("/api/resumes/upload", fd)) as UploadResult;
    if (res.status === "parsed") {
      msg.value = `Parsed: ${res.full_name || "Candidate"}. Full analysis is running in the background — open their profile in a few moments for scores, or use Run if you need to refresh.`;
    } else if (res.status === "failed") {
      err.value = `File received but resume parsing failed. ${parseFailureHint(res)}`;
    } else {
      msg.value = `Saved (status: ${res.status}). See candidate #${res.id} in the list.`;
    }
  } catch (e: unknown) {
    err.value = fmtFetchError(e);
  } finally {
    endUpload();
    selectedFiles.value = [];
  }
}

function fmtFetchError(e: unknown): string {
  const f = e as { data?: { detail?: string | { msg?: string }[] }; message?: string };
  const d = f.data?.detail;
  if (typeof d === "string") {
    return d;
  }
  if (Array.isArray(d) && d[0] && typeof d[0] === "object" && d[0].msg) {
    return String(d[0].msg);
  }
  if (e instanceof Error) {
    return e.message;
  }
  return String(e);
}

async function bulk(files: File[]) {
  err.value = "";
  const ic = validatedIcOrNull();
  if (icInput.value.trim() && ic === null) {
    return;
  }
  const label = files.length === 1 ? files[0].name : `${files.length} files`;
  beginUpload(label);
  const fd = new FormData();
  files.forEach((f) => fd.append("files", f));
  if (positionApply.value.trim()) {
    fd.append("position", positionApply.value.trim());
  }
  if (ic) {
    fd.append("ic", ic);
  }
  try {
    const r = await uploadBulk(fd);
    msg.value = `Batch #${r.batch_id}: ${r.processed} ok, ${r.failed} failed. For successful parses, full analysis is running in the background.`;
  } catch (e: unknown) {
    err.value = fmtFetchError(e);
  } finally {
    endUpload();
    selectedFiles.value = [];
  }
}
</script>

<style scoped>
@keyframes stripe-slide {
  0% { transform: translateX(-150%); }
  100% { transform: translateX(400%); }
}
.progress-stripe {
  animation: stripe-slide 1.4s ease-in-out infinite;
}
</style>
