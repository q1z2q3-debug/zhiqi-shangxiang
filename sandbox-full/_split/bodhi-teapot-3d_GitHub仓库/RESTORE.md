# bodhi-teapot-3d_GitHub仓库.zip · 分卷还原

原包 `菩提壶_拓扑三视/bodhi-teapot-3d_GitHub仓库.zip`（114.0 MB）超过 GitHub 单文件 100MB 硬限，按 80MB 原始字节切片，不重压缩、不改内容。

```bash
cat part-*.bin > bodhi-teapot-3d_GitHub仓库.zip   # 见下方命名说明
```

分片文件名为 `part-001`、`part-002`…（无扩展名），还原时按序号拼接：

```bash
cat part-001 part-002 > bodhi-teapot-3d_GitHub仓库.zip
sha256sum bodhi-teapot-3d_GitHub仓库.zip   # 应等于 d77640ef5b15d2ff95299dcd6ebc69989c860602a80d6dc10cbc8e50be05b8cd
```

| 分片 | 字节 | sha256 |
|---|---|---|
| part-001 | 83886080 | 4efd28a4ee49bda12030ffcaa3069bbe1ac850fa340f5c35a6fa015ac55de292 |
| part-002 | 35603563 | 8d078705e4eb2f22af75f1d2fc845905cf48c54fc1816cbd0e5860cef4d287dc |

原包 sha256：`d77640ef5b15d2ff95299dcd6ebc69989c860602a80d6dc10cbc8e50be05b8cd`，总字节 `119489643`。
