# 中文依赖解析器

把 dmitropolsky/assemblies 中基于集合演算的英文依赖解析器迁移到中文。

## 运行

需要 Python 3.9 及以上。

```sh
pip install -r requirements.txt
python main.py
```

程序依次解析 `test_cases.py` 中的全部测试用例，打印每句的分词、依赖 `(头词, 依存词, 标签)` 以及是否与期望一致，最后给出通过数。全部跑完约 50 秒。

## 文件

| 文件 | 内容 |
|---|---|
| `brain.py` | 集合演算模拟器，复制自原仓库；第 414 行给 `truncnorm.rvs` 加了 `random_state=rng`，使结果完全由种子决定 |
| `parser_brain.py` | 与语言无关的解析核心（抑制状态、project*、逐词解析、读出），由原仓库 `parser.py` 整理而来 |
| `chinese_parser.py` | 中文语法：脑区、词汇表、各词性的规则、读出规则、jieba 分词与动作选择 |
| `test_cases.py` | 全部测试句与手写的期望依赖 |
| `main.py` | 一键运行入口 |
