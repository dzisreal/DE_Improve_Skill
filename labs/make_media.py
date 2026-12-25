#!/usr/bin/env python3
"""Tạo file PDF, ảnh, audio, video giả lập cho tuần 6, gồm cả file hỏng.

Chạy: uv run python make_media.py   (kết quả ở data/raw/assets, đáp án ở data/expected_media.json)
"""
import json
from pathlib import Path
import wave

import av
from PIL import Image

OUT = Path(__file__).resolve().parent / 'data'


def text_pdf(pages):
    """PDF tối thiểu có text thật, mỗi phần tử là một trang."""
    kids = ' '.join(f'{4 + 2 * i} 0 R' for i in range(len(pages)))
    objects = ['<< /Type /Catalog /Pages 2 0 R >>', f'<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>',
               '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    for i, text in enumerate(pages):
        stream = f'BT /F1 12 Tf 72 720 Td ({text}) Tj ET'
        objects += [f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {5 + 2 * i} 0 R '
                    '/Resources << /Font << /F1 3 0 R >> >> >>',
                    f'<< /Length {len(stream)} >>\nstream\n{stream}\nendstream']
    body, offsets = b'%PDF-1.4\n', []
    for number, content in enumerate(objects, 1):
        offsets.append(len(body))
        body += f'{number} 0 obj\n{content}\nendobj\n'.encode()
    xref = ''.join(f'{offset:010} 00000 n \n' for offset in offsets)
    return body + (f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n{xref}'
                   f'trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{len(body)}\n%%EOF\n').encode()


def main():
    folder = OUT / 'raw' / 'assets'
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'report-V005.pdf').write_bytes(text_pdf(['Vehicle V005 inspection. Fault code P0A80.', 'Action: replace module.']))

    photo = Image.new('RGB', (640, 480), (30, 90, 160))
    exif = Image.Exif()
    exif[0x013B] = 'Nguyen Van A (synthetic)'  # Artist: dữ liệu cá nhân giả trong EXIF
    photo.save(folder / 'dashboard-V005.jpg', exif=exif)
    photo.save(folder / 'png-named-as.jpg', format='PNG')  # đuôi file không đúng nội dung

    with wave.open(str(folder / 'cabin-V005.wav'), 'wb') as audio:
        audio.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        audio.writeframes(b'\0\0' * 32000)  # 2 giây im lặng

    with av.open(str(folder / 'dashcam-V005.mp4'), 'w') as container:
        stream = container.add_stream('mpeg4', rate=10)
        codec = stream.codec_context
        codec.width, codec.height, codec.pix_fmt = 320, 240, 'yuv420p'
        for i in range(30):
            frame = av.VideoFrame.from_image(Image.new('RGB', (320, 240), (i * 8, 0, 0)))
            container.mux(stream.encode(frame))
        container.mux(stream.encode())

    for name in ('report-V005.pdf', 'dashboard-V005.jpg', 'cabin-V005.wav', 'dashcam-V005.mp4'):
        (folder / f'corrupt-{name}').write_bytes((folder / name).read_bytes()[:20])

    (OUT / 'expected_media.json').write_text(json.dumps({
        'report-V005.pdf': {'mime': 'application/pdf', 'pages': 2, 'fault_codes': ['P0A80']},
        'dashboard-V005.jpg': {'mime': 'image/jpeg', 'width': 640, 'height': 480},
        'png-named-as.jpg': {'mime': 'image/png', 'width': 640, 'height': 480},
        'cabin-V005.wav': {'sample_rate': 16000, 'channels': 1, 'duration_s': 2.0},
        'dashcam-V005.mp4': {'width': 320, 'height': 240, 'fps': 10, 'duration_s': 3.0},
        'summary': {'quarantined': 4}}, indent=1) + '\n')
    print(f'Đã tạo {len(list(folder.iterdir()))} file tại {folder}')


if __name__ == '__main__':
    main()
