'在原文里认出文件和文件夹，不读事实，也不做发现'
from __future__ import annotations
lazy import re

__all__=['文件引用规则','文件夹引用规则']

令牌表达式=re.compile(r'(?<!\S)(@"[^"\n]+"|@[^\s]+)')#空白边界上的 @ 或 @"
标点尾巴=re.compile(r'[.,;:!?，。；：！？]+$')#句末标点，引号路径不剥

class 文件文件夹规则工具:
    '原文里的文件与文件夹引用'

    @staticmethod
    def 下一路径(文本:str,起点:int,文件夹:bool)->dict|None:
        '从起点起找下一个文件或目录引用'
        for 匹配 in 令牌表达式.finditer(文本,起点):
            令牌=匹配.group(0)
            if 令牌.startswith('@"'):#引号路径保留内部标点
                原始=令牌
            else:
                原始=标点尾巴.sub('',令牌)#句末标点留在引用外面
            if len(原始)<=1:
                continue
            路径=原始[1:]
            if 路径.startswith('"'):
                路径=路径[1:]
            if 路径.endswith('"'):
                路径=路径[:-1]
            if 路径.endswith('/')!=文件夹:#文件不要尾斜杠，目录必须有
                continue
            段列表=[段名 for 段名 in re.split(r'[\\/]',路径) if 段名]
            if len(段列表)>0:
                标签=段列表[-1]
            else:#根目录没有末段
                标签=原始[1:]
            return {
                'start':匹配.start(),
                'end':匹配.start()+len(原始),#不含被剥掉的标点
                'data':{'path':路径,'label':标签},
            }
        return None

    @staticmethod
    def 匹配文件(文本:str,起点:int,读取上下文:object=None)->dict|None:
        '最近一条不带尾斜杠的文件引用。不读事实'
        候选=文件文件夹规则工具.下一路径(文本,起点,False)
        if 候选 is None:
            return None
        结果={'id':'file'}
        结果.update(候选)
        return 结果

    @staticmethod
    def 匹配文件夹(文本:str,起点:int,读取上下文:object=None)->dict|None:
        '最近一条带尾斜杠的目录引用。不读事实'
        候选=文件文件夹规则工具.下一路径(文本,起点,True)
        if 候选 is None:
            return None
        结果={'id':'folder'}
        结果.update(候选)
        return 结果

文件引用规则={
    'id':'file',
    'order':30,
    'match':文件文件夹规则工具.匹配文件,
}

文件夹引用规则={
    'id':'folder',
    'order':30,
    'match':文件文件夹规则工具.匹配文件夹,
}
