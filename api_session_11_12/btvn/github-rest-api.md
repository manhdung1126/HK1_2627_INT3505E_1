# Phân tích GitHub REST API

## Các pattern được sử dụng

| Pattern | Ví dụ | Cách áp dụng |
|---|---|---|
| Standard methods | `GET /repos/{owner}/{repo}/issues`, `POST /repos/{owner}/{repo}/issues` | Dùng GET để đọc danh sách và POST để tạo issue. Tạo thành công trả HTTP 201. |
| Partial update | `PATCH /repos/{owner}/{repo}/issues/{issue_number}` với `{"title":"Tiêu đề mới"}` | Chỉ cập nhật trường được gửi, các trường khác giữ giá trị hiện có. |
| Pagination | `GET /repos/octocat/Hello-World/issues?per_page=2&page=1` | Giới hạn số mục mỗi trang bằng `per_page`, chọn trang bằng `page` và đi tiếp bằng URL trong header `Link`. |
| Filtering và sorting | `GET /repos/{owner}/{repo}/issues?state=open&labels=bug&sort=updated&direction=desc` | Lọc issue đang mở có nhãn bug, sắp xếp theo thời điểm cập nhật giảm dần trước khi phân trang. |
| Cross references | Các trường `repository_url`, `comments_url`, `events_url` trong issue | Tham chiếu đến repository, bình luận và sự kiện qua URL để client truy xuất khi cần. |
| Custom methods | `POST /repos/{owner}/{repo}/actions/runs/{run_id}/cancel` | Biểu diễn thao tác hủy workflow run bằng endpoint riêng. HTTP 202 cho biết yêu cầu hủy đã được tiếp nhận. |

## Anti-pattern — Hierarchy quá sâu

Endpoint liệt kê jobs của một lần chạy lại workflow.

```http
GET /repos/{owner}/{repo}/actions/runs/{run_id}/attempts/{attempt_number}/jobs
```

Đường dẫn đi qua repository, run và attempt trước khi tới jobs. Client phải giữ đủ owner, repo, run ID và số attempt để tạo URL. Cách này làm URL dài và tăng phụ thuộc vào cấu trúc phân cấp, tương ứng dấu hiệu “hierarchies quá sâu”.

Một phương án thiết kế ngắn hơn là `GET /workflow-runs/{run_id}/jobs?attempt=2`, với kiểm tra quyền ở phía server. Đây là phương án đề xuất, GitHub dùng owner và repo để thể hiện ngữ cảnh repository và quyền truy cập, nên độ sâu này có đánh đổi về khả năng đọc và tổ chức API. API cũng có endpoint truy cập trực tiếp một job là `GET /repos/{owner}/{repo}/actions/jobs/{job_id}`.

## Kết quả gọi thử

```http
GET https://api.github.com/repos/octocat/Hello-World/issues?state=open&per_page=2&page=1
Accept: application/vnd.github+json
X-GitHub-Api-Version: 2022-11-28
```

Kết quả nhận HTTP 200, body là mảng có 2 mục với `state: open`. Header `Link` có `rel="next"`, xác nhận API cung cấp đường dẫn tới trang tiếp theo. Các endpoint tạo, cập nhật và hủy được đối chiếu qua tài liệu chính thức.

GitHub xem pull request là một loại issue, nên endpoint Issues có thể trả cả issue và pull request.
