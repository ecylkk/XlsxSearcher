"""多文件名搜索的离线验证（不依赖 PyQt5）。

    python tools/check_multi_keyword.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.indexer import IndexManager  # noqa: E402
from core.keywords import split_keywords  # noqa: E402
from core.searcher import Searcher  # noqa: E402


def build_manager():
    db_path = os.path.join(tempfile.mkdtemp(prefix='xs_kw_'), 'index.db')
    manager = IndexManager(db_path=db_path)
    files = [
        ('2024 年度报表.xlsx', {'汇总': '销售额 100', '明细': '客户 A'}),
        ('预算表.xlsx', {'预算': '人力成本 50'}),
        ('季度总结.xlsx', {'Q1': '净利润 20'}),
        ('销售数据.xlsx', {'月度': '销量 3'}),
    ]
    for name, sheets in files:
        manager.add_file(
            name,
            os.path.join('/data', name),
            1.0,
            list(sheets.keys()),
            list(sheets.values()),
        )
    return manager


def names(results):
    return sorted(r['filename'] for r in results)


def check(label, actual, expected):
    ok = actual == sorted(expected)
    print(('PASS' if ok else 'FAIL'), label, actual)
    if not ok:
        raise SystemExit(f'{label}: expected {sorted(expected)}, got {actual}')


def main():
    manager = build_manager()
    searcher = Searcher(manager)

    # 1) 关键字拆分
    assert split_keywords('a, b；c、d e') == ['a', 'b', 'c', 'd', 'e']
    assert split_keywords('“2024 年度报表” 预算') == ['2024 年度报表', '预算']
    assert split_keywords('"  "') == []
    assert split_keywords('A, a') == ['A']
    print('PASS split_keywords')

    # 2) 英文逗号：多个文件名 OR
    res = searcher.search(name_keyword='2024, 预算表')
    check('逗号分隔多个文件名', names(res), ['2024 年度报表.xlsx', '预算表.xlsx'])

    # 3) 中文逗号/顿号/分号/空格混合
    res = searcher.search(name_keyword='预算表，季度总结、销售数据 2024')
    check('混合分隔符', names(res),
          ['2024 年度报表.xlsx', '预算表.xlsx', '季度总结.xlsx', '销售数据.xlsx'])

    # 4) 引号包住含空格的文件名，只命中一个
    res = searcher.search(name_keyword='"2024 年度报表" 预算')
    check('引号短语', names(res), ['2024 年度报表.xlsx', '预算表.xlsx'])

    # 5) 与单元格条件组合：AND
    res = searcher.search(name_keyword='预算, 销售', cell_keyword='销量')
    check('名称多词 + 单元格 AND', names(res), ['销售数据.xlsx'])

    # 6) 子表名多词
    res = searcher.search(name_keyword='汇总, 月度')
    check('子表名多词', names(res), ['2024 年度报表.xlsx', '销售数据.xlsx'])

    # 7) 精确匹配按每个词分别生效
    res = searcher.search(name_keyword='预算表.xlsx, 季度总结.xlsx', match_mode='exact')
    check('精确匹配多词', names(res), ['预算表.xlsx', '季度总结.xlsx'])

    # 8) 兼容旧单串接口
    res = manager.search(name_keyword='预算表')
    check('兼容单串 name_keyword', names(res), ['预算表.xlsx'])

    # 9) 别名多词解析（英文配置名 -> 中文子表）
    alias_path = os.path.join(os.path.dirname(manager.db_path), 'map.txt')
    manager.replace_sheet_aliases(
        alias_path,
        [('TextConfig', '汇总'), ('BudgetConfig', '预算')],
    )
    res = searcher.search(name_keyword='TextConfig, BudgetConfig')
    check('英文别名多词', names(res), ['2024 年度报表.xlsx', '预算表.xlsx'])

    # 10) 空输入不查
    assert searcher.search(name_keyword='   ') == []
    print('PASS 空输入')


if __name__ == '__main__':
    main()
    print('\nALL PASS')
