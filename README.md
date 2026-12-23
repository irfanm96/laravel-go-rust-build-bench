# Laravel for Go and Laravel for Rust: build times

How long it takes to build two applications, measured in two places:

- **On the server** the application runs on, on four AWS server sizes.
- **On AWS CodeBuild**, after which the result is copied to the server.

The applications are the Laravel for Go and Laravel for Rust applications from
[laravel-php-go-rust-bench-v2](https://github.com/irfanm96/laravel-php-go-rust-bench-v2), copied here unchanged:

| Folder | What it is |
| --- | --- |
| `go/` | Laravel for Go 0.3 application |
| `rust/` | Laravel for Rust 0.3 application |
| `frontend/` | The React frontend both of them build with Vite |

Each build compiles the application and builds the frontend (`npm ci`, `npm run build`).

## Cases

| Case | What changes before the build |
| --- | --- |
| Cold | Nothing is cached: a new application on the server. |
| Warm | Nothing: the same commit is built again. |
| Small change | One line of application code. |

Each case runs three times; the report shows every run and the median.

Results and the report follow when the runs are done.
