frontend/
├── public/
│   └── index.html
│
├── src/
│   ├── api/                           ✅ Đã có (cần kiểm tra nội dung)
│   │   ├── client.ts
│   │   ├── auth.ts
│   │   ├── problems.ts
│   │   ├── submissions.ts
│   │   ├── plagiarism.ts
│   │   ├── stats.ts
│   │   ├── users.ts
│   │   ├── admin.ts
│   │   └── index.ts
│   │
│   ├── assets/                        🆕 CẦN THÊM
│   │   ├── images/
│   │   └── fonts/
│   │
│   ├── components/                    ⚠️ Có thư mục, thiếu nội dung
│   │   ├── CodeEditor/
│   │   │   └── MonacoEditor.tsx
│   │   ├── Common/                    🆕 CẦN THÊM NỘI DUNG
│   │   │   ├── Loading.tsx
│   │   │   ├── Modal.tsx
│   │   │   ├── ProtectedRoute.tsx
│   │   │   ├── Toast.tsx
│   │   │   ├── Pagination.tsx
│   │   │   └── SearchBar.tsx
│   │   ├── Layout/                    🆕 CẦN THÊM NỘI DUNG
│   │   │   ├── Header.tsx
│   │   │   ├── Footer.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   └── Layout.tsx
│   │   ├── ProblemCard/               🆕 CẦN THÊM NỘI DUNG
│   │   │   └── ProblemCard.tsx
│   │   ├── Users/                     🆕 THIẾU HOÀN TOÀN
│   │   │   ├── UserList.tsx
│   │   │   ├── UserDetail.tsx
│   │   │   ├── UserForm.tsx
│   │   │   ├── UserFilters.tsx
│   │   │   ├── PendingTeachers.tsx
│   │   │   └── UserStatsCard.tsx
│   │   └── Dashboard/                 🆕 THIẾU HOÀN TOÀN
│   │       ├── StatsCards.tsx
│   │       ├── ActivityChart.tsx
│   │       └── RecentSubmissions.tsx
│   │
│   ├── hooks/                         ⚠️ Có thư mục, thiếu nội dung
│   │   ├── useAuth.ts
│   │   ├── useLocalStorage.ts
│   │   ├── useWebSocket.ts
│   │   ├── useDebounce.ts
│   │   ├── usePagination.ts
│   │   └── index.ts
│   │
│   ├── pages/                         ⚠️ Có thư mục, thiếu nội dung
│   │   ├── auth/
│   │   │   ├── Login.tsx
│   │   │   ├── Register.tsx
│   │   │   └── ForgotPassword.tsx
│   │   ├── dashboard/
│   │   │   ├── StudentDashboard.tsx
│   │   │   ├── TeacherDashboard.tsx
│   │   │   └── AdminDashboard.tsx
│   │   ├── problems/
│   │   │   ├── ProblemList.tsx
│   │   │   ├── ProblemDetail.tsx
│   │   │   └── ProblemCreate.tsx
│   │   ├── submissions/
│   │   │   ├── SubmissionList.tsx
│   │   │   └── SubmissionDetail.tsx
│   │   ├── plagiarism/
│   │   │   ├── PlagiarismReport.tsx
│   │   │   └── PlagiarismComparison.tsx
│   │   ├── profile/
│   │   │   └── Profile.tsx
│   │   └── users/                     🆕 THIẾU HOÀN TOÀN
│   │       ├── UserListPage.tsx
│   │       ├── UserDetailPage.tsx
│   │       ├── UserCreatePage.tsx
│   │       ├── UserEditPage.tsx
│   │       └── PendingTeachersPage.tsx
│   │
│   ├── router/                        🆕 THIẾU HOÀN TOÀN
│   │   ├── index.tsx
│   │   ├── PrivateRoute.tsx
│   │   └── routes.ts
│   │
│   ├── store/                         ⚠️ Có thư mục, thiếu nội dung
│   │   ├── authStore.ts
│   │   ├── problemStore.ts
│   │   ├── submissionStore.ts
│   │   ├── plagiarismStore.ts
│   │   ├── statsStore.ts
│   │   ├── adminStore.ts
│   │   ├── userStore.ts               🆕 THIẾU
│   │   └── index.ts
│   │
│   ├── styles/                        ⚠️ Có thư mục, thiếu nội dung
│   │   ├── globals.css
│   │   ├── variables.css
│   │   └── index.ts
│   │
│   ├── types/                         ⚠️ Có thư mục, cần cập nhật
│   │   ├── user.ts
│   │   ├── problem.ts
│   │   ├── submission.ts
│   │   ├── plagiarism.ts
│   │   ├── stats.ts
│   │   ├── common.ts
│   │   └── index.ts
│   │
│   ├── utils/                         ⚠️ Có thư mục, thiếu nội dung
│   │   ├── constants.ts
│   │   ├── formatters.ts
│   │   ├── validators.ts
│   │   ├── storage.ts
│   │   └── index.ts
│   │
│   ├── App.tsx                        ⚠️ Cần tạo/hoàn thiện
│   ├── main.tsx                       ⚠️ Cần tạo/hoàn thiện
│   └── vite-env.d.ts                  ✅ Đã có
│
├── .env                               🆕 CẦN TẠO
├── .gitignore                         🆕 CẦN TẠO
├── index.html                         🆕 CẦN TẠO
├── package.json                       🆕 CẦN TẠO
├── tsconfig.json                      🆕 CẦN TẠO
├── tsconfig.node.json                 🆕 CẦN TẠO
├── vite.config.ts                     🆕 CẦN TẠO
└── README.md                          🆕 CẦN TẠO