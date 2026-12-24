# 中文依赖解析器

把 dmitropolsky/assemblies 里的英文解析器改成能解析中文句子。

## 运行

```sh
pip install -r requirements.txt
python main.py
```

会依次解析 `test_cases.py` 里的所有句子，打印分词、依赖和是否正确，最后统计正确个数，大概要跑 40 秒（我们用的是 Python 3.13）。

## 文件

- `brain.py`：原仓库的文件，只改了第 414 行，给 `truncnorm.rvs` 加上 `random_state=rng`，这样同一个种子每次结果都一样
- `parser_brain.py`：解析部分，包括抑制状态、投影和读出
- `chinese_parser.py`：中文的脑区、词汇表、各词性的规则、分词，以及 `ChineseParserBrain`
- `test_cases.py`：测试句子和期望的依赖
- `main.py`：运行入口
