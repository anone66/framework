# 后端公共方法、公共 Jar 与编码约束（Backend Common）

> 本文件登记**本项目实际可用**的后端公共 jar 依赖、工具类、基础基类与封装规范。
> 执行 `init-project.py --sync` 时，本文件会自动编译进后端编码触发规则（Cursor `.mdc` / Claude `.claude/rules/` / Antigravity & Codex 后端规则），让 AI 写后端代码时直接正确复用。

## 1. 公共 Jar 依赖清单（严禁私自引入重复轮子）

| 依赖坐标 / 模块名 | 提供的核心能力 | 使用场景与版本说明 |
| :--- | :--- | :--- |
| _示例：`com.xxx:common-core`_ | _统一返回 `R<T>`、全局异常 `BizException`、上下文用户 `UserContext`_ | _所有业务 Service/Controller 必须复用_ |

## 2. 后端公共方法与基类速查

| 类 / 方法 | 位置（包路径） | 用途与调用注意事项 |
| :--- | :--- | :--- |
| _示例：`BizAssert.notNull(...)`_ | _`com.xxx.common.util.BizAssert`_ | _业务参数断言统一抛 `BizException`_ |

## 3. 本项目后端特殊约束 / 避坑记录

- _（例如：统一分页参数、逻辑删除字段名、事务传播规则、禁止使用的旧工具类等）_
