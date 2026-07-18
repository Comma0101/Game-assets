from PIL import Image

from pipeline.imagegen.base import GenRequest, GenResult, ImageGenAdapter


class FakeImageGen(ImageGenAdapter):
    name = "fake"

    def generate(self, req: GenRequest) -> GenResult:
        req.out_dir.mkdir(parents=True, exist_ok=True)
        h = abs(hash(req.brief.name))
        color = (h % 256, (h // 256) % 256, (h // 65536) % 256)
        img = Image.new("RGB", (300, 100), color)
        out = req.out_dir / "turnaround.png"
        img.save(out)
        return GenResult(image_path=out)
