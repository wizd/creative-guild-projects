import { EPD_HEIGHT, EPD_WIDTH } from '../shared/epd-palette.js';
import type { AdapterName, ProceduralStyle, ServerConfigInfo } from '../shared/types.js';
import { decodeImageBuffer, type RgbaImage } from './dither.js';
import { generateProceduralArtwork } from './procedural-art.js';

export interface GenerationRequest {
  prompt: string;
  style?: ProceduralStyle;
  adapter?: AdapterName;
}

export interface GenerationOutput {
  image: RgbaImage;
  adapterUsed: AdapterName;
  resolvedStyle: string;
  note?: string;
}

export function getAdaptersInfo(): ServerConfigInfo['adapters'] {
  const hasOpenAi = Boolean(process.env.OPENAI_API_KEY?.trim());
  const hasComfy = Boolean(process.env.COMFYUI_URL?.trim());
  return [
    {
      id: 'offline-procedural',
      name: 'Offline Procedural Art Engine',
      configured: true,
      requiresKey: false,
      note: 'Built-in zero-dependency 6-color optimized engine (works immediately with no API key)',
    },
    {
      id: 'openai-images',
      name: 'OpenAI Images (BYOK)',
      configured: hasOpenAi,
      requiresKey: true,
      note: hasOpenAi
        ? `Ready (${process.env.OPENAI_IMAGE_MODEL || 'gpt-image-1'})`
        : 'Set OPENAI_API_KEY in .env to enable cloud image generation & Whisper STT',
    },
    {
      id: 'comfyui',
      name: 'Local ComfyUI Workflow',
      configured: hasComfy,
      requiresKey: false,
      note: hasComfy
        ? `Connected to ${process.env.COMFYUI_URL}`
        : 'Set COMFYUI_URL (e.g. http://127.0.0.1:8188) to route prompts to local Stable Diffusion / Flux',
    },
  ];
}

export function resolveDefaultAdapter(): AdapterName {
  const envVal = process.env.DEFAULT_ADAPTER as AdapterName | undefined;
  if (envVal === 'openai-images' && process.env.OPENAI_API_KEY?.trim()) return 'openai-images';
  if (envVal === 'comfyui' && process.env.COMFYUI_URL?.trim()) return 'comfyui';
  return 'offline-procedural';
}

async function generateWithOpenAi(prompt: string): Promise<RgbaImage> {
  const apiKey = process.env.OPENAI_API_KEY?.trim();
  if (!apiKey) {
    throw new Error('OPENAI_API_KEY is not configured');
  }
  const baseUrl = (process.env.OPENAI_BASE_URL || 'https://api.openai.com/v1').replace(/\/+$/, '');
  const model = process.env.OPENAI_IMAGE_MODEL || 'gpt-image-1';
  const styledPrompt = `${prompt}. Bold composition, vivid primary pigments, high contrast, museum wall print suitable for 6-color e-paper display.`;

  const res = await fetch(`${baseUrl}/images/generations`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${apiKey}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      model,
      prompt: styledPrompt,
      size: '1536x1024',
      response_format: 'b64_json',
    }),
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`OpenAI Images API error (${res.status}): ${errText.slice(0, 200)}`);
  }
  const json = (await res.json()) as { data?: Array<{ b64_json?: string; url?: string }> };
  const first = json.data?.[0];
  if (first?.b64_json) {
    return decodeImageBuffer(Buffer.from(first.b64_json, 'base64'));
  }
  if (first?.url) {
    const imgRes = await fetch(first.url);
    return decodeImageBuffer(Buffer.from(await imgRes.arrayBuffer()));
  }
  throw new Error('OpenAI Images API returned no image data');
}

async function generateWithComfyUi(prompt: string): Promise<RgbaImage> {
  const baseUrl = process.env.COMFYUI_URL?.trim().replace(/\/+$/, '');
  if (!baseUrl) {
    throw new Error('COMFYUI_URL is not configured');
  }
  const ckpt = process.env.COMFYUI_CHECKPOINT || 'sd_xl_base_1.0.safetensors';
  const workflow = {
    '1': { class_type: 'CheckpointLoaderSimple', inputs: { ckpt_name: ckpt } },
    '2': { class_type: 'CLIPTextEncode', inputs: { text: `${prompt}, museum art print, bold pigments`, clip: ['1', 1] } },
    '3': { class_type: 'CLIPTextEncode', inputs: { text: 'blurry, low contrast, watermark, text', clip: ['1', 1] } },
    '4': { class_type: 'EmptyLatentImage', inputs: { width: 832, height: 512, batch_size: 1 } },
    '5': {
      class_type: 'KSampler',
      inputs: {
        seed: Math.floor(Math.random() * 1e9),
        steps: 20,
        cfg: 7.0,
        sampler_name: 'euler',
        scheduler: 'normal',
        denoise: 1,
        model: ['1', 0],
        positive: ['2', 0],
        negative: ['3', 0],
        latent_image: ['4', 0],
      },
    },
    '6': { class_type: 'VAEDecode', inputs: { samples: ['5', 0], vae: ['1', 2] } },
    '7': { class_type: 'SaveImage', inputs: { filename_prefix: 'voicecanvas', images: ['6', 0] } },
  };

  const queueRes = await fetch(`${baseUrl}/prompt`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt: workflow }),
  });
  if (!queueRes.ok) {
    throw new Error(`ComfyUI /prompt failed (${queueRes.status})`);
  }
  const { prompt_id: promptId } = (await queueRes.json()) as { prompt_id: string };

  for (let attempt = 0; attempt < 60; attempt++) {
    await new Promise((r) => setTimeout(r, 1000));
    const histRes = await fetch(`${baseUrl}/history/${promptId}`);
    if (!histRes.ok) continue;
    const hist = (await histRes.json()) as Record<
      string,
      { outputs?: Record<string, { images?: Array<{ filename: string; subfolder: string; type: string }> }> }
    >;
    const imgInfo = hist[promptId]?.outputs?.['7']?.images?.[0];
    if (imgInfo) {
      const viewUrl = `${baseUrl}/view?filename=${encodeURIComponent(imgInfo.filename)}&subfolder=${encodeURIComponent(imgInfo.subfolder)}&type=${encodeURIComponent(imgInfo.type)}`;
      const imgRes = await fetch(viewUrl);
      return decodeImageBuffer(Buffer.from(await imgRes.arrayBuffer()));
    }
  }
  throw new Error('ComfyUI generation timed out after 60s');
}

export async function generateArtworkImage(req: GenerationRequest): Promise<GenerationOutput> {
  const chosen = req.adapter || resolveDefaultAdapter();
  const style = req.style || 'auto';

  if (chosen === 'openai-images') {
    const image = await generateWithOpenAi(req.prompt);
    return { image, adapterUsed: 'openai-images', resolvedStyle: style };
  }
  if (chosen === 'comfyui') {
    const image = await generateWithComfyUi(req.prompt);
    return { image, adapterUsed: 'comfyui', resolvedStyle: style };
  }

  const { image, resolvedStyle } = generateProceduralArtwork(req.prompt, style, EPD_WIDTH, EPD_HEIGHT);
  return { image, adapterUsed: 'offline-procedural', resolvedStyle };
}

/**
 * Transcribe 16kHz 16-bit mono WAV audio uploaded by ESP32-S3 or web browser.
 * Uses BYOK OpenAI Whisper when OPENAI_API_KEY is present; otherwise falls back
 * gracefully to explicit prompt header or deterministic acoustic mood prompt.
 */
export async function transcribeVoiceWav(wavBuffer: Buffer, fallbackPrompt?: string): Promise<{ text: string; engine: string }> {
  const apiKey = process.env.OPENAI_API_KEY?.trim();
  if (apiKey && wavBuffer.length > 44) {
    const baseUrl = (process.env.OPENAI_BASE_URL || 'https://api.openai.com/v1').replace(/\/+$/, '');
    const form = new FormData();
    form.append('file', new Blob([new Uint8Array(wavBuffer)], { type: 'audio/wav' }), 'voice.wav');
    form.append('model', process.env.OPENAI_STT_MODEL || 'whisper-1');
    const res = await fetch(`${baseUrl}/audio/transcriptions`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${apiKey}` },
      body: form,
    });
    if (res.ok) {
      const data = (await res.json()) as { text?: string };
      if (data.text?.trim()) {
        return { text: data.text.trim(), engine: 'openai-whisper' };
      }
    }
  }

  if (fallbackPrompt && fallbackPrompt.trim()) {
    return { text: fallbackPrompt.trim(), engine: 'prompt-override' };
  }

  // Offline deterministic acoustic signature mapping (for zero-key testing with real WAV uploads)
  const durationSec = Math.max(0.5, (Math.max(0, wavBuffer.length - 44) / 32000));
  const themes = [
    'Misty ink-wash mountains at dusk with a lone ferryboat',
    'Ukiyo-e sunset over indigo ocean waves and snow peak',
    'Botanical woodblock print with bamboo leaves and red berries',
    'Starry nocturne aurora over pine forest horizon',
    'Bauhaus geometric museum print in red, blue, and ochre',
  ];
  const idx = wavBuffer.length % themes.length;
  return {
    text: `${themes[idx]} (${durationSec.toFixed(1)}s voice capture)`,
    engine: 'offline-voice-fallback',
  };
}
