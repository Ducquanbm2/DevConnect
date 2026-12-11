# DevConnect – Nền tảng chia sẻ kiến thức công nghệ và bài viết kỹ thuật

DevConnect là nền tảng web chuyên biệt dành cho kỹ sư phần mềm, sinh viên CNTT và người yêu công nghệ để viết, chia sẻ và thảo luận các bài viết kỹ thuật có mã nguồn (Markdown + Syntax Highlighting + Series học tập).

---

## 1. Tài liệu Dự án (Chuẩn Quy trình Công nghệ Phần mềm)

Toàn bộ tài liệu đặc tả và quy tắc làm việc của nhóm nằm trong thư mục [`docs/`](docs/):

1. **Khởi tạo & Quản lý Dự án:**
   - [Project Charter](docs/project_chapter.md) – Tuyên bố dự án, phạm vi & phân công 4 thành viên.
   - [Project Proposal](docs/DevConnect-ProjectProposal.md) – Đề cương chi tiết 15 tuần.
2. **Phân tích Yêu cầu (SRS - Giai đoạn 1):**
   - [Báo cáo Phân tích Yêu cầu](docs/DevConnect-AnalysisReport.md) – Danh sách Stakeholder, 11 User Stories (`US-01` $\rightarrow$ `US-11`), 12 NFR, Quy tắc nghiệp vụ (`BR-01` $\rightarrow$ `BR-10`), Use Case Diagram & Đặc tả chi tiết 11 Use Case.
3. **Thiết kế Hệ thống (SDD - Giai đoạn 2):**
   - [Tài liệu Thiết kế Hệ thống](docs/SYSTEM_DESIGN.md) – Sơ đồ CSDL (ERD 9 bảng), Class Diagram, Sequence Diagrams và bảng Đặc tả RESTful API Contract.
   - [Kiến trúc Dự kiến](docs/ARCHITECTURE.md) – Kiến trúc 3 tầng (`Next.js` – `FastAPI` – `PostgreSQL`).
   - [Đặc tả Giao diện Frontend](docs/DevConnect-Frontend-Specs.md) – Thiết kế UI/UX & Prototype.
4. **Quy tắc Làm việc & Đóng góp (BẮT BUỘC ĐỌC):**
   - [**Bộ Quy tắc & Quy trình Phát triển (Team Rules)**](docs/DEVELOPMENT_PROCESS.md) – Phân công module, Gitflow, Conventional Commits, Kiến trúc 3 tầng, Chuẩn JSON API & 10 Quy tắc nghiệp vụ bất khả xâm phạm.
   - [Hướng dẫn Đóng góp nhanh](docs/CONTRIBUTING.md)
   - [Rules cho AI Coding Agent](AGENTS.md) (`.agents/rules/devconnect-rules.md`)

---

## 2. Cấu trúc Thư mục Dự án

```text
DevConnect/
├── backend/                  # FastAPI (Python 3.11) + SQLAlchemy 2.0 + Alembic
│   ├── app/
│   │   ├── api/v1/endpoints/ # Tầng HTTP Router/Controller (không viết SQL trực tiếp)
│   │   ├── core/             # Config, JWT Security, Exceptions, Standard Response
│   │   ├── db/               # SQLAlchemy Session & Declarative Base
│   │   ├── models/           # 9 Bảng ORM (User, Article, Tag, Series, Comment, Vote, Bookmark)
│   │   ├── schemas/          # Pydantic v2 Request/Response Schemas
│   │   ├── services/         # Tầng Business Logic & Ownership checks (BR-01 -> BR-10)
│   │   └── main.py           # FastAPI Application Entrypoint
│   └── tests/                # Pytest Unit & API Integration Tests
├── frontend/                 # Next.js 16 (App Router, TypeScript, TailwindCSS, ByteMD)
│   └── src/
│       ├── app/              # Next.js Pages & Layouts
│       ├── components/       # UI Components dùng chung
│       ├── features/         # Các phân hệ nghiệp vụ
│       ├── lib/              # Axios API Client (tự động đính kèm JWT)
│       └── types/            # TypeScript Interfaces đồng bộ với Backend
├── docs/                     # Tài liệu SRS, System Design, Team Rules
├── docker-compose.yml        # Khởi chạy PostgreSQL 15 + Backend + Frontend
└── .env.example              # File mẫu cấu hình biến môi trường
```

---

## 3. Hướng dẫn Khởi chạy Nhanh (Quick Start)

### Cách 1: Chạy toàn bộ Demo qua Nginx bằng Docker Compose (Khuyên dùng)
```bash
# 1. Tạo file .env từ mẫu (đã cấu hình NEXT_PUBLIC_API_URL=/api/v1 qua Nginx và CORS cho cổng 8080/3000)
cp .env.example .env

# 2. Khởi chạy PostgreSQL 15, Backend (tự chạy alembic upgrade head), Frontend và Nginx
docker compose up --build -d

# 3. Nạp dữ liệu demo (idempotent, chỉ chạy trong development/test)
docker compose exec backend python -m app.db.seed
```
* **Địa chỉ Demo chính thức (qua Nginx Reverse Proxy):** `http://localhost:8080`
* **Frontend Health Check (qua Nginx):** `http://localhost:8080/api/health`
* **Backend + PostgreSQL Health Check (qua Nginx):** `http://localhost:8080/api/v1/health` (`200` khi DB sẵn sàng, `503` khi DB ngừng hoạt động)
* **Migration thủ công (khi cần):** `docker compose exec backend alembic upgrade head`
* **Debug trực tiếp Backend/Frontend (tùy chọn phát triển local):** `http://localhost:8000/docs` và `http://localhost:3000` (nếu chạy Frontend riêng không qua Nginx, đặt `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1`).
* **Lưu ý bảo mật triển khai công khai (Hardening):** Các giá trị mặc định trong `.env.example` / `docker-compose.yml` (`ENVIRONMENT=development`, `ADMIN_SEED_PASSWORD`, `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`) chỉ dùng cho môi trường dev/demo cục bộ. Trước khi triển khai thật cần đặt `ENVIRONMENT=production`, secret mạnh riêng, xóa `ADMIN_SEED_PASSWORD` (không chạy seed demo) và giữ bật `AUTH_RATE_LIMIT_ENABLED=true`.

### Cách 2: Chạy Backend & Test ở máy Local (Python 3.11)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Chạy linter, migration & unit test
ruff check .
alembic upgrade head
pytest -v

# Chạy dev server
uvicorn app.main:app --reload --port 8000
```

### Cách 3: Kiểm tra & Build Frontend ở máy Local (Node 24.12.0 + npm 11.6.2)
Dự án cố định phiên bản **Node `24.12.0`** (`.nvmrc`, `frontend/Dockerfile`, `.github/workflows/ci.yml`) kèm **npm `11.6.2`** để đồng bộ `frontend/package-lock.json`.
```bash
cd frontend
npm ci --ignore-scripts
npm run lint
npm run typecheck
npm run build
```

### Sao lưu và Phục hồi (NFR-12)
* **Bash (Linux/macOS):**
  * Sao lưu: `./scripts/backup.sh backups`
  * Phục hồi vào DB & thư mục/volume tách biệt:
    `./scripts/restore.sh backups/<timestamp> <target_db> [target_uploads_dir]`
    (hoặc đặt biến `TARGET_UPLOADS_VOLUME=<volume_name>` khi phục hồi vào Docker volume riêng).
* **PowerShell (Windows):**
  * Sao lưu: `./scripts/backup.ps1 -BackupDir backups`
  * Phục hồi vào DB & thư mục/volume tách biệt:
    `./scripts/restore.ps1 -BackupPath backups/<timestamp> -TargetDb <target_db> -TargetUploadsDir <target_uploads_dir>`
    (hoặc truyền `-TargetUploadsVolume <volume_name>`).
