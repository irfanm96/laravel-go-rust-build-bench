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

## Results

Report: https://irfanm96.github.io/laravel-go-rust-build-bench/

Every run, with each deployment step's time, is in [`docs/results.json`](docs/results.json).
`python3 docs/build.py` builds the report from it.

Medians, build step in seconds (* one run):

| Build | t3.small | m8g.medium | t3.large | t3.xlarge | CodeBuild x86_64 | CodeBuild arm64 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Go, cold | 126 | 100 | 122 | 71 | 88* | 81* |
| Go, warm | 14 | 10 | 7 | 9 | 45 | 45 |
| Go, small change | 16 | 9 | 10 | 9 | 51 | 50 |
| Rust, cold | 633 | 494 | 604 | 321 | 252* | 238* |
| Rust, warm | 616 | 488 | 595 | 318 | 107 | 106 |
| Rust, small change | 618 | 489 | 616 | 318 | 110 | 117 |

- Rust built faster on CodeBuild in every case. On the servers the compiled output was not kept between
  deployments, so a warm build took as long as a cold one.
- Go built faster on the servers once anything was cached; a CodeBuild build always included sending the code,
  starting a builder and copying the result back.
- Follow-up (24 December): with a compile cache kept on the server, Rust on a t3.small took 183 s warm and 184 s after a
  small change (616 and 618 s without it). Most of what is left is the application's own crate, which the release profile
  (`lto = "thin"`, `codegen-units = 1`) compiles on one thread.
