# WP01 PR01-D：RFC 8785 Canonicalization 与 SHA-256 Digest

- 工作包：WP01 E1
- 子任务：PR01-D
- 基线：PR01-C 已合并后的 main
- 性质：Canonicalizer/DigestProvider ports、RFC 8785 adapter、TaskRequestFactory canonicalization adapter
- 安全状态：execution_enabled=false；所有 Executor disabled；Production Credential Issuer Disabled

## 1. 规范与算法

- Canonicalization：RFC 8785 JSON Canonicalization Scheme（JCS）。
- Canonical bytes：UTF-8 bytes，不带 BOM、不带额外空白。
- Object property names：按 UTF-16 code units 排序。
- Arrays：保持原顺序。
- Strings：使用 JCS/ECMAScript JSON string serialization；拒绝 lone surrogate。
- Numbers：使用 IEEE-754/ECMAScript 兼容序列化；负零规范化为 0；拒绝 NaN、Infinity 和浮点溢出。
- Duplicate object keys：必须在 StrictJsonParser 阶段拒绝，canonicalizer 不负责猜测重复键语义。
- Digest：SHA-256(canonical_bytes)，输出 64 字符小写 HexDigest。
- canonicalization_version：固定为 rfc8785/1。

生产代码不得用 json.dumps(sort_keys=True) 代替 JCS。TaskRequestFactory 中的 json.dumps 仅用于既有 64 KiB 容量测量，不参与 canonical bytes 或 digest。

## 2. 依赖选型与供应链记录

### Python Host implementation

- Distribution：rfc8785 0.1.4
- Upstream：trailofbits/rfc8785.py
- License：Apache-2.0
- Runtime dependencies：无
- Wheel：rfc8785-0.1.4-py3-none-any.whl
- SHA-256：520d690b448ecf0703691c76e1a34a24ddcd4fc5bc41d589cb7c58ec651bcd48
- Requirements：requirements-canonicalization.txt 使用精确版本、wheel hash 和 --require-hashes；CI 使用 --only-binary=:all:。
- Upstream main review point：65be666d0a1cb10045df20854eecd96c58a37a07（2026-12-02）。

PyPI wheel 在本次审查中未发现可验证的 provenance attestation。通过精确版本、wheel SHA-256、Apache-2.0 license review、无运行时依赖和标准向量测试降低风险；不得去掉 hash pin 或改用未锁定版本。该 provenance 缺口保留为供应链风险记录。

### Node independent cross-check

- Distribution：canonicalize 5.1.0（dev/test dependency only）
- Upstream：erdtman/canonicalize
- License：Apache-2.0
- Runtime dependencies：无
- Node engine：>=22
- package-lock.json 固定 registry tarball URL 与 SHA-512 integrity。
- Upstream master review point：31fb117afde3ef305b2e1d99bde539bf6300bc62（2026-09-18）。

Node implementation 仅用于 CI cross-language test，不进入 Firefox extension bundle，不进入 Windows Host runtime。

## 3. Supported Number Domain

Python rfc8785 0.1.4 实现对整数采用安全整数范围：

- 最小值：-(2^53 - 1)
- 最大值：2^53 - 1

超出范围的 Python int 不会被静默转换、舍入或编码为浮点数；canonicalizer fail closed，TaskRequestFactory 将其映射为 TASK_JSON_INVALID。需要更大整数的业务字段必须使用规范定义的字符串表示，不能自行扩展数字序列化规则。

这是一项明确的 CLEA 输入域限制。升级算法库或放宽范围必须单独评估跨语言一致性、RFC 8785 兼容性和历史 digest 稳定性。

## 4. Architecture

- ports/canonicalizer.py：Canonicalizer 与 DigestProvider protocols。
- infrastructure/jcs_canonicalizer.py：Rfc8785Canonicalizer 与 Sha256DigestProvider。
- application/task_request_factory.py：DefaultTaskPayloadCanonicalizer 将两个 port 组合为 TaskRequestFactory 所需的 TaskPayloadCanonicalizer。
- domain/task.py：TaskDigest 包装 HexDigest；TaskRequest 保存 canonical_payload_bytes、task_digest、canonicalization_version。
- 错误只暴露固定 CanonicalizationFailure，不回显用户参数、路径、命令或异常详情。

Rfc8785Canonicalizer 只接受 ImmutableJsonObject，先生成深拷贝 JSON tree，再调用库。SHA-256 provider 只对已 canonicalize 的 bytes 计算摘要，不重新解析或序列化。

## 5. Shared Cross-Language Vectors

tests/fixtures/jcs-vectors.json 同时被 Python 与 Node 测试读取，覆盖：

- 空对象；
- 嵌套对象和数组；
- UTF-16 property ordering（含 BMP 与 supplementary-plane 字符）；
- 字符串控制字符、引号、反斜线和 slash；
- 1e+30、1e-7、1e-6、浮点舍入和负零；
- 数组顺序保持。

Python 测试使用 rfc8785 0.1.4，Node 测试使用 canonicalize 5.1.0；两边都必须逐字节匹配同一组固定 canonical 输出。另覆盖安全整数边界、非法 surrogate、SHA-256 固定向量，以及 TaskRequestFactory 端到端 canonical bytes/digest。

## 6. CI and installation

CI 在 Ubuntu 与 Windows Server 2022 两个平台：

1. 使用 requirements-canonicalization.txt 通过 pip --require-hashes 安装 Python wheel；
2. 使用 package-lock.json 通过 npm ci --ignore-scripts 安装 Node 测试依赖；
3. 执行 Python/JavaScript tests、compileall、扩展构建与 package verification。

Node dependency 只在测试环境安装；Python dependency 是 Host canonicalization runtime dependency。任何依赖升级都必须更新版本、hash/integrity、license/provenance 记录和共享向量结果。

## 7. Non-goals and Safety

- 不接入 EventStore、TaskStore、SQLite、UoW、Native Host handler 或 Firefox Extension。
- 不改变现有已存任务、Task Protocol 1.0 字段或 Native Messaging v1 行为。
- 不创建生产 Token、ExecutionAttempt、Idempotency record 或 Evidence。
- 不调用 Executor、不启动进程、不运行 Shell/PowerShell。
- execution_enabled=false；所有 Executor disabled；Production Credential Issuer Disabled。

## 8. Acceptance

- [ ] Python RFC 8785 library version/hash/license reviewed and pinned.
- [ ] Node independent implementation version/integrity/license pinned for CI only.
- [ ] Python and Node outputs match every shared vector byte-for-byte.
- [ ] UTF-16 property order, string escaping, float formatting and negative zero verified.
- [ ] Unsafe integer and invalid Unicode fail closed.
- [ ] SHA-256 digest equals fixed known vectors.
- [ ] TaskRequestFactory emits JCS bytes, TaskDigest and canonicalization_version.
- [ ] No production use of json.dumps(sort_keys=True).
- [ ] Ubuntu and Windows Server 2022 CI pass.
- [ ] No Host/Extension execution behavior changed.
