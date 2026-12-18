"""一键运行：解析全部测试用例，打印分词、依赖和是否与期望一致。"""
from chinese_parser import parse
from test_cases import TEST_CASES


def main():
    passed = 0
    for index, case in enumerate(TEST_CASES, 1):
        words, dependencies = parse(case.sentence)
        # Dependency 是 namedtuple，可直接与期望的普通元组比较；依赖顺序不影响结果
        is_correct = sorted(dependencies) == sorted(case.expected)
        if is_correct:
            passed += 1
        print(f"[{index}] {case.pattern}  {case.sentence}")
        print("    分词：" + " / ".join(words))
        for head, dependent, label in dependencies:
            print(f"    ({head}, {dependent}, {label})")
        print("    结果：" + ("正确" if is_correct else f"错误，期望 {case.expected}"))
    print(f"共 {len(TEST_CASES)} 个测试用例，正确 {passed} 个")


if __name__ == "__main__":
    main()
