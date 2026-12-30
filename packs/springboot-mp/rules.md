# Pack 规则：Spring Boot 3 + MyBatis-Plus（springboot-mp）

> 仅当 `project-profile.yaml` 启用 `springboot-mp` 时生效。

## 1. 架构与分层纪律
- 严格遵循 `controller → service / service.impl → mapper`，`entity` 与外部 `dto / vo` 隔离，不把数据库实体直接暴露给前端。
- Controller 只做参数校验、鉴权标注、调用 Service 与封装返回，禁止在 Controller 堆砌业务逻辑或事务。
- 禁止模块/包之间出现循环依赖；长 I/O（外部 HTTP、SSH、跨库调用）禁止包在数据库写事务锁内。

## 2. 安全一票否决红线（命中即 BLOCK）
- **注入防护**：全部 SQL 必须参数化（MyBatis `#{}`），严禁 `${}` 拼接用户输入；文件路径访问必须校验目录穿越（`..` 与软链逃逸）。
- **认证与越权**：受保护接口必须校验登录态与操作权限/数据归属范围；审批类业务必须校验“提交人 != 审批人”。
- **敏感信息**：口令、私钥、令牌、凭据禁止硬编码，禁止打印进应用日志、接口报错详情或明文审计字段。

## 3. 后端测试要求
- 核心业务规则、状态流转与权限/异常分支必须编写自动化测试（优先对齐 Given-When-Then 验收场景）。
- 禁止跳过测试（`-DskipTests`）作为交付验证结论；禁止用纯 Mock 内部方法替代真实逻辑校验。
