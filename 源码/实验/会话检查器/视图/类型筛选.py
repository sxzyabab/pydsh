'已确认的类型筛选会留下匹配嵌套行所需的祖先'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用

class 检查器类型筛选:
    '大小写不敏感的包含匹配。查询两侧的星号与不写星号相同'
    def __init__(自身,查询:str):
        '去掉两端空白和两端星号。中间的星号保留，大小写也保留'
        文本=查询.strip()
        while 文本.startswith('*'):
            文本=文本[1:]
        while 文本.endswith('*') and 文本!='':
            文本=文本[:-1]
        自身.查询=文本.strip()
        自身.小写查询=自身.查询.lower()

    @property
    def 生效(自身)->bool:
        '空查询或只有星号时不限制表格'
        return 自身.小写查询!=''

    def 匹配(自身,类型:object)->bool:
        '未生效时任何类型都算匹配。类型还没有时不算'
        if not 自身.生效:
            return True
        if not isinstance(类型,str):
            return False
        return 自身.小写查询 in 类型.lower()

    def 套用(自身,行列表:list,类型于:可调用)->dict:
        '留下匹配行和它们的祖先。匹配到的后代即使父块原来合着也先打开'
        #没有限制时，原顺序全部算匹配
        if not 自身.生效:
            return {'rows':行列表,'matches':set(记录行['key'] for 记录行 in 行列表)}
        #先标出类型命中的行
        匹配键=set()
        for 记录行 in 行列表:
            if 自身.匹配(类型于(记录行['key'])):
                匹配键.add(记录行['key'])
        按键={}
        for 记录行 in 行列表:
            按键[记录行['key']]=记录行
        #再沿父链补祖先
        保留=set(匹配键)
        for 行键 in 匹配键:
            记录行=按键.get(行键)
            父键=None if 记录行 is None else 记录行.get('parent')
            while 父键 is not None and 父键 not in 保留:
                保留.add(父键)
                父行=按键.get(父键)
                父键=None if 父行 is None else 父行.get('parent')
        #有留下子行的父要打开，好看见匹配后代
        分支=set()
        for 行键 in 保留:
            记录行=按键.get(行键)
            父键=None if 记录行 is None else 记录行.get('parent')
            if 父键 is not None:
                分支.add(父键)
        #按原顺序交出，并清掉原来的展开状态
        结果=[]
        for 记录行 in 行列表:
            if 记录行['key'] not in 保留:
                continue
            纯行={}
            for 字段,内容 in 记录行.items():
                if 字段!='disclosure':
                    纯行[字段]=内容
            if 记录行['key'] in 分支:
                纯行['disclosure']='open'
            结果.append(纯行)
        return {'rows':结果,'matches':匹配键}

    def 建议(自身,行列表:list,类型于:可调用)->list:
        '从全部已加载行取不重复的匹配类型，不看已经滤掉的子集'
        类型集=set()
        for 记录行 in 行列表:
            类型=类型于(记录行['key'])
            if isinstance(类型,str) and 自身.匹配(类型):
                类型集.add(类型)
        结果=list(类型集)
        结果.sort()
        return 结果#同步返回，不再让出一次微任务
