"""AI Video Studio PT • cliente local para o ComfyUI."""
import argparse
import http.client
import json
import re
import secrets
from pathlib import Path

PROFILES = {
    "Rascunho": (640, 352, 49),
    "Intermediário": (832, 480, 81),
    "HD": (1280, 704, 121),
}
MODELS = {
    "UNETLoader": ("unet_name", "wan2.2_ti2v_5B_fp16.safetensors"),
    "VAELoader": ("vae_name", "wan2.2_vae.safetensors"),
    "CLIPLoader": ("clip_name", "umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
}


def workflow(prompt, profile="Rascunho", vertical=False, image="", seed=None):
    prompt, image = prompt.strip(), image.strip()
    if not prompt:
        raise ValueError("Descreva a cena primeiro.")
    if image and not re.fullmatch(r'[^/\\:*?"<>|\x00-\x1f]+\.(png|jpe?g|webp)', image, re.I):
        raise ValueError("Use só o nome da foto na pasta input, como produto.png.")
    if seed is None:
        seed = secrets.randbits(48)
    if not 0 <= seed < 2**53:
        raise ValueError("Use uma semente entre 0 e 9007199254740991.")
    w, h, frames = PROFILES[profile]
    if vertical:
        w, h = h, w
    graph = {}

    def node(kind, **inputs):
        key = str(len(graph) + 1)
        graph[key] = {"class_type": kind, "inputs": inputs}
        return [key, 0]

    def loader(kind, **kw):
        field, filename = MODELS[kind]
        return node(kind, **{field: filename}, **kw)

    model = loader("UNETLoader", weight_dtype="default")
    clip = loader("CLIPLoader", type="wan", device="default")
    vae = loader("VAELoader")
    positive = node("CLIPTextEncode", clip=clip, text=prompt)
    negative = node("CLIPTextEncode", clip=clip, text="blurry, distorted, watermark, flicker")
    extra = {"start_image": node("LoadImage", image=image)} if image else {}
    latent = node("Wan22ImageToVideoLatent", vae=vae, width=w, height=h,
                  length=frames, batch_size=1, **extra)
    shifted = node("ModelSamplingSD3", model=model, shift=8.0)
    samples = node("KSampler", model=shifted, positive=positive, negative=negative,
                   latent_image=latent, seed=seed, steps=20, cfg=5.0,
                   sampler_name="uni_pc", scheduler="simple", denoise=1.0)
    frames_out = node("VAEDecode", samples=samples, vae=vae)
    video = node("CreateVideo", images=frames_out, fps=24.0)
    node("SaveVideo", video=video, filename_prefix="video/StudioPT",
         format="mp4", codec="h264")
    return graph


def request(port, path, graph=None):
    if not 1 <= port <= 65535:
        raise ValueError("Porta inválida.")
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        body = json.dumps({"prompt": graph}).encode() if graph else None
        conn.request("POST" if graph else "GET", path, body,
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        raw = response.read()
        if response.status != 200:
            raise ValueError(f"ComfyUI HTTP {response.status}: {raw[:350].decode(errors='replace')}")
        return json.loads(raw)
    finally:
        conn.close()


def check(port, graph):
    info = request(port, "/object_info")
    missing = sorted({n["class_type"] for n in graph.values()} - info.keys())
    for kind, (field, name) in MODELS.items():
        if kind in info:
            spec = info[kind]["input"]["required"][field]
            options = spec[0] if isinstance(spec[0], list) else spec[1].get("options", [])
            if name not in options:
                missing.append(name)
    if missing:
        raise ValueError("Faltam nós ou arquivos: " + ", ".join(missing))
    return "ComfyUI conectado. Nós e modelos encontrados."


def submit(port, graph):
    check(port, graph)
    return request(port, "/prompt", graph)["prompt_id"]


def status(port, job):
    if not re.fullmatch("[a-zA-Z0-9_-]+", job):
        raise ValueError("Identificador inválido.")
    data = request(port, "/history/" + job).get(job)
    if not data:
        return "Sem resultado no histórico. Confira a fila do ComfyUI."
    if data["status"]["status_str"] == "error":
        return "Falha na geração. Verifique o registro do ComfyUI."
    files = [f.get("filename") for out in data["outputs"].values()
             for items in out.values() if isinstance(items, list)
             for f in items if isinstance(f, dict) and f.get("filename")]
    return "Concluído em output/video: " + ", ".join(files) if files else "Confira o histórico no ComfyUI."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", default="")
    parser.add_argument("--perfil", choices=PROFILES, default="Rascunho")
    parser.add_argument("--vertical", action="store_true")
    parser.add_argument("--foto", default="")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--porta", type=int, default=8000)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--enviar", action="store_true")
    actions.add_argument("--status")
    actions.add_argument("--verificar", action="store_true")
    args = parser.parse_args()
    try:
        if args.status:
            print(status(args.porta, args.status))
        elif args.verificar:
            print(check(args.porta, workflow("teste", image=args.foto)))
        elif args.prompt:
            graph = workflow(args.prompt, args.perfil, args.vertical, args.foto, args.seed)
            print(submit(args.porta, graph) if args.enviar else json.dumps(graph, indent=2))
        else:
            parser.error("Informe --prompt, --verificar ou --status. Para a janela, abra iniciar.pyw.")
    except (ValueError, OSError, KeyError, http.client.HTTPException) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
