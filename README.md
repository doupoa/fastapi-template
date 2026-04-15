# FastAPI Backend Template

基于 FastAPI 的后端项目模板，提取自成熟项目，包含常用的基础组件和模块。

## 项目结构

```
fastapi-template/
├── .env                  # 基础环境变量（无敏感信息）
├── .env.dev              # 开发环境变量（需填写实际值）
├── .env.prod             # 生产环境变量（需填写实际值）
├── .gitignore
├── config.py             # Pydantic Settings 配置管理
├── main.py               # 应用入口 & 工厂函数
├── requirements.txt      # Python 依赖
├── db/                   # 数据库模块
│   ├── __init__.py       # 异步引擎、会话管理、自动建表
│   ├── inserts/          # 插入操作封装
│   ├── selects/          # 查询操作封装
│   └── updates/          # 更新操作封装
├── model/                # 数据模型
│   ├── database.py       # SQLAlchemy ORM 模型
│   ├── response.py       # 统一响应模型 & 错误码
│   └── request/          # 请求体模型
├── router/               # 路由模块
│   └── admin/            # 管理端接口（含示例）
├── static/               # 静态文件目录
│   └── avatar/           # 头像存储
├── utils/                # 工具模块
│   ├── cache.py          # Redis 连接池管理器（单例）
│   ├── crypt.py          # JWT 认证 & 密码加解密
│   ├── dependencies.py   # FastAPI 依赖项（用户认证）
│   ├── generate.py       # 通用生成工具
│   ├── logger.py         # Loguru 日志配置
│   └── token_manager.py  # Token 状态管理（黑/白名单）
└── logs/                 # 日志目录（运行时生成）
```

## 包含组件

| 组件               | 说明                                                      |
| ------------------ | --------------------------------------------------------- |
| **配置管理**       | Pydantic Settings + dotenv，支持 dev/prod 多环境切换      |
| **数据库**         | SQLAlchemy 2.0 异步引擎 + aiomysql，自动建表 + 默认管理员 |
| **Redis 缓存**     | 异步连接池管理器（单例），支持预热和 keep-alive           |
| **JWT 认证**       | access_token / refresh_token 双 token 机制                |
| **Token 状态管理** | Redis 实现 token 黑/白名单，支持批量撤销                  |
| **密码加密**       | bcrypt 哈希                                               |
| **统一响应**       | 标准化 Response 模型 + 错误码自动映射                     |
| **日志系统**       | Loguru + 文件轮转 + 第三方库日志拦截                      |
| **CORS 中间件**    | 开发/生产环境自动切换                                     |
| **静态文件**       | 头像等静态资源托管                                        |

## 示例接口

| 方法 | 路径                  | 说明                          |
| ---- | --------------------- | ----------------------------- |
| POST | `/admin/user/login`   | 用户登录（返回 JWT + Cookie） |
| GET  | `/admin/user/info`    | 获取当前用户信息（需认证）    |
| POST | `/admin/user/refresh` | 刷新 Token                    |

## 快速开始

1. **安装依赖**

   ```bash
   pip install -r requirements.txt
   ```

2. **配置环境变量**

   复制 `.env.dev` 并修改其中的数据库连接和 JWT 密钥：

   ```bash
   # 必须修改的配置项
   MYSQL_URL=mysql+aiomysql://root:your_password@localhost:3306/your_database?charset=utf8mb4
   JWT_SECRET_KEY=your_random_secret_key
   JWT_REFRESH_SECRET_KEY=your_random_refresh_key
   ```

3. **启动服务**

   ```bash
   # 开发模式
   python main.py

   # 或使用 uvicorn
   uvicorn main:app --reload --port 8000

   # 生产模式（Gunicorn）
   ENVIRONMENT=prod gunicorn -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 main:app
   ```

4. **访问文档**

   开发环境下访问 `http://localhost:8000/docs` 查看 Swagger 文档。

## 扩展指南

- **添加新表**：在 `model/database.py` 中定义新的 ORM 模型
- **添加新接口**：在 `router/admin/` 下新建路由文件，并在 `__init__.py` 中注册
- **添加数据库操作**：在 `db/selects/`、`db/inserts/`、`db/updates/` 中封装
- **添加请求模型**：在 `model/request/` 中定义 Pydantic 模型
- **添加新错误码**：在 `model/response.py` 的 `code_map` 中添加

## 注意事项

- `.env.dev` 和 `.env.prod` 已加入 `.gitignore`，避免敏感信息泄露
- 首次启动会自动创建数据库表和管理员账户（账号: admin，密码见终端输出）
- 生产环境请务必修改 JWT 密钥为强随机字符串
