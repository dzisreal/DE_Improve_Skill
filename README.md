# DE Improve Skill

Môi trường tự học hướng tới **Senior Data Engineer / Data Architect**, cùng bộ
Codex skills có thể cài global và tái sử dụng trên Linux, macOS hoặc cloud workspace.

## Học theo lộ trình

Lộ trình 8 tuần bám JD Data Engineer VinFast. Mỗi tuần có lý thuyết, bài tập theo
ngày, cài đặt cần thêm và cửa kiểm tra.

1. Đọc [lộ trình](docs/learning/vinfast-8-week-plan.md) và [cách tự chấm, review](docs/learning/review-guide.md).
2. Bắt đầu [tuần 1](docs/learning/week-01-foundations.md), chỉ cần Python.
3. Trước tuần 2, [cài lab](docs/learning/setup.md): Docker và `uv`.

| Tuần | Bài học |
|---|---|
| 1 | [Grain, thời gian, Python, retry](docs/learning/week-01-foundations.md) |
| 2 | [Ingestion, file format, ClickHouse một node](docs/learning/week-02-ingestion-clickhouse.md) |
| 3 | [ClickHouse nhiều shard](docs/learning/week-03-clickhouse-shards.md) |
| 4 | [dbt, dimensional model, SCD2 trên cụm](docs/learning/week-04-dbt-modelling.md) |
| 5 | [Airflow và Spark](docs/learning/week-05-airflow-spark.md) |
| 6 | [Dữ liệu phi cấu trúc](docs/learning/week-06-unstructured.md) |
| 7 | [Catalog, bảo mật, erasure, vận hành](docs/learning/week-07-governance-operations.md) |
| 8 | [Promotion, demo, phỏng vấn thử](docs/learning/week-08-promotion-interview.md) |

[Đặc tả capstone](docs/learning/vinfast-capstone.md) giữ tiêu chí nghiệm thu; [bài đánh
giá 120 phút](docs/learning/vinfast-baseline-assessment.md) dùng làm rubric. Code lab
nằm trong [`labs/`](labs/compose.yaml).

## Cài bộ skills

Chuẩn bị Git, Python **3.9+** và Codex. Installer chỉ dùng Python standard library,
không cần pip, Node.js, cloud account hoặc credential.

```sh
git clone https://github.com/dzisreal/DE_Improve_Skill.git
cd DE_Improve_Skill
python3 scripts/validate_bundle.py
python3 codex-global-skills/install.py --check
python3 codex-global-skills/install.py
```

Dùng `main` hoặc một commit đã được kiểm chứng. Mở chat Codex mới sau khi cài.
Mặc định skills nằm trong `~/.agents/skills/`, dùng
cho mọi project của **cùng tài khoản trên cùng máy**. Cài trên cloud không tự cài
trên Mac hay môi trường cloud khác.

## Bộ skills

| Skill | Nhiệm vụ | Nguồn |
|---|---|---|
| `socratic-tutor` | Đánh giá, hỏi đáp và ôn tập theo từng kỹ năng | Jane Street |
| `data-architect` | Phản biện kiến trúc dữ liệu, recovery, governance và trade-off | Magnus |
| `requesting-code-review` | Review code Python/tooling theo requirements và test | Superpowers |
| `data-review` | Review SQL/model, grain, contracts và downstream impact | Aurora Payments |
| `data-platform-reliability-reviewer` | Review retry, replay, checkpoint và vận hành platform | Vaquar Khan |

Ví dụ: `Dùng $socratic-tutor đánh giá kiến thức CDC của tôi, hỏi từng câu.`
Ví dụ: `Dùng $data-review review thay đổi SQL trên nhánh này so với main.`

## Tài liệu

- [Cài đặt, cập nhật và gỡ bỏ trên Linux/macOS](docs/installation.md)
- [Sử dụng skills và phân biệt phạm vi global/project](docs/usage.md)
- [Kiểm tra, đóng gói và bảo trì nguồn](docs/maintenance.md)
- [Tài liệu PR đầu: global DE skills](docs/prs/001-global-de-skills.md)
- [Quy tắc cộng tác](AGENTS.md)
- [Nguồn và checksum từng file](codex-global-skills/manifest.json)

## Kiểm tra và đóng gói

```sh
python3 scripts/validate_bundle.py
python3 -m unittest discover -s tests -v
python3 scripts/package_skills.py
```

Artifact được tạo tại `dist/codex-global-skills.zip`, kèm file SHA-256. Source của
các skill đã được lưu trong repo: cài từ checkout hoặc ZIP không phải tải lại
upstream. CI chạy kiểm tra trên Linux và macOS.

## Phạm vi

Installer không sửa global `AGENTS.md`, không cài hook, không kết nối MCP và không
tạo tài nguyên cloud. Các MCP JSON đi kèm là ví dụ cấu hình chưa được kích hoạt.
Tài nguyên bên thứ ba giữ license riêng trong thư mục skill tương ứng. Kiểm tra
cài đặt không phải benchmark chứng minh chất lượng dạy học hoặc review của AI.
