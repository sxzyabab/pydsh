'对一份已校验索引做过滤、模糊匹配和排序'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy import time,unicodedata,threading
lazy from ....基础设施.通用工具 import 紧凑json编码

__all__=['市场搜索']

构建块=500#每处理这么多个插件让出一次

@数据类(frozen=True)
class 搜索命中:
    '一个插件在这次查询里的序号和合计分数'
    序号:int
    分数:int

class 搜索词工具:
    '把查询或字段文本拆成搜索词'
    @staticmethod
    def 搜索词(文本:str)->list:
        'NFKC 后拆成词。汉字系连续段变成二字组并保留末字，其余连续段整段为一个词'
        规范=unicodedata.normalize('NFKC',文本)
        词表=[]
        缓冲=[]
        缓冲是汉字=None

        def 收下():
            '把当前段收成词'
            nonlocal 缓冲是汉字
            if len(缓冲)==0:
                return
            一段=''.join(缓冲)
            缓冲.clear()
            if not 缓冲是汉字:
                词表.append(一段)
            else:
                字符表=list(一段)
                for 位置 in range(1,len(字符表)):
                    词表.append(字符表[位置-1]+字符表[位置])
                词表.append(字符表[-1])
            缓冲是汉字=None

        for 字符 in 规范:
            类别=unicodedata.category(字符)
            if 类别[:1] not in ('L','M','N'):
                收下()
                continue
            码位=ord(字符)
            汉字=False
            if 0x1100<=码位<=0x11FF or 0x2E80<=码位<=0x2FDF:#谚文字母或部首
                汉字=True
            elif 码位 in (0x3005,0x3006,0x3007,0x303B) or 0x3040<=码位<=0x30FF:#々〆〇与假名，含ー
                汉字=True
            elif 0x31F0<=码位<=0x31FF or 0x3400<=码位<=0x4DBF or 0x4E00<=码位<=0x9FFF:#小假名与汉字
                汉字=True
            elif 0xAC00<=码位<=0xD7AF or 0xF900<=码位<=0xFAFF or 0xFF66<=码位<=0xFF9D:#谚文音节、兼容汉字、半角片假名
                汉字=True
            elif 0x20000<=码位<=0x3FFFF:#扩展区
                汉字=True
            if len(缓冲)>0 and 汉字!=缓冲是汉字:
                收下()
            缓冲.append(字符)
            缓冲是汉字=汉字
        收下()
        return 词表#尚未小写，匹配时再降

class 本地化文本工具:
    '本地化字段的语言变体'
    @staticmethod
    def 变体(文本:object)->list:
        '本地化文本的每一种语言'
        if 文本 is None:
            return []
        if isinstance(文本,str):
            return [文本]
        if isinstance(文本,dict):
            return [值 for 值 in 文本.values() if isinstance(值,str)]
        return []

class 市场搜索:
    '对一份索引匹配查询。第一次带文本的查询才建词表'
    def __init__(自身,索引:dict):
        '记下已校验索引'
        自身.索引=索引
        自身.引擎=None#词到 (插件序号, 字段权重)
        自身.构建锁=threading.Lock()

    def 选择(自身,选择条件:dict)->list:
        '选出匹配的插件并排好序'
        插件表=自身.索引['plugins']
        文本=选择条件.get('text') or ''
        得分={}
        if len(搜索词工具.搜索词(文本))==0:
            位置表=list(range(len(插件表)))
        else:
            for 命中 in 自身.搜索(文本):
                得分[命中.序号]=命中.分数
            位置表=sorted(得分)
        标签表=选择条件.get('labels') or []
        分类=选择条件.get('category')
        匹配=[]
        for 位置 in 位置表:
            元数据=插件表[位置]['metadata']
            if 分类 is not None and 元数据.get('category')!=分类:
                continue
            已有标签=元数据.get('labels') or []
            if any(标签 not in 已有标签 for 标签 in 标签表):
                continue
            匹配.append(位置)
        return [插件表[位置] for 位置 in 自身.排序(匹配,选择条件['sort'],得分)]

    def 搜索(自身,文本:str)->list:
        '确保词表已建，再按 AND 匹配'
        if 自身.引擎 is None:
            with 自身.构建锁:
                if 自身.引擎 is None:
                    自身.引擎=自身.构建()
        查询词表=[词.lower() for 词 in 搜索词工具.搜索词(文本)]
        每词=[]
        for 查询词 in 查询词表:
            本次={}
            for 索引词,出现表 in 自身.引擎.items():
                if 索引词.startswith(查询词):
                    可匹配=True
                elif len(查询词)<4:
                    可匹配=False
                else:
                    距离上限=min(2,round(0.2*len(查询词)))#五分之一，最多 2；至少四字时不会是 0
                    if abs(len(查询词)-len(索引词))>距离上限:
                        距离=距离上限+1
                    else:
                        上一行=list(range(len(索引词)+1))
                        距离=距离上限+1
                        for 左字序号,左字 in enumerate(查询词):
                            本行=[左字序号+1]
                            行最小=左字序号+1
                            for 右字序号,右字 in enumerate(索引词):
                                替换代价=0 if 左字==右字 else 1
                                本距=min(上一行[右字序号+1]+替换代价,上一行[右字序号]+1,本行[右字序号]+1)#替换、插入、删除
                                本行.append(本距)
                                if 本距<行最小:
                                    行最小=本距
                            if 行最小>距离上限:
                                距离=距离上限+1
                                break
                            上一行=本行
                        else:
                            距离=上一行[-1]
                    可匹配=距离<=距离上限
                if not 可匹配:
                    continue
                for 序号,权重 in 出现表:
                    本次[序号]=本次.get(序号,0)+权重
            if len(本次)==0:
                return []
            每词.append(本次)
        候选=set(每词[0])
        for 本次 in 每词[1:]:
            候选&=set(本次)
        结果=[]
        for 序号 in 候选:
            分数=0
            for 本次 in 每词:
                分数+=本次[序号]
            结果.append(搜索命中(序号,分数))
        return 结果

    def 构建(自身)->dict:
        '名称与标题权重 3，关键词 2，其余 1'
        元数据=自身.索引['metadata']
        分类表=元数据.get('categories') or {}
        标签声明=元数据.get('labels') or {}
        引擎={}

        def 放入(词语:str,序号:int,权重:int):
            '小写后记入'
            小写词=词语.lower()
            if 小写词=='':
                return
            出现=引擎.get(小写词)
            if 出现 is None:
                出现=[]
                引擎[小写词]=出现
            出现.append((序号,权重))

        for 序号,插件 in enumerate(自身.索引['plugins']):
            插件元=插件['metadata']
            分类标识=插件元.get('category')
            分类标题=[] if 分类标识 is None else 本地化文本工具.变体((分类表.get(分类标识) or {}).get('title'))
            标签标题=[]
            for 标签 in 插件元.get('labels') or []:
                标签标题.extend(本地化文本工具.变体((标签声明.get(标签) or {}).get('title')))
            字段={
                'name':(插件.get('name') or '',3),
                'title':('\n'.join(本地化文本工具.变体(插件.get('title'))),3),
                'keywords':('\n'.join(关键词 for 关键词 in (插件元.get('keywords') or []) if isinstance(关键词,str)),2),
                'description':('\n'.join(本地化文本工具.变体(插件.get('description'))),1),
                'author':(插件.get('author') if isinstance(插件.get('author'),str) else '',1),
                'taxonomy':('\n'.join(分类标题+标签标题),1),
            }
            for 文本,权重 in 字段.values():
                for 词语 in 搜索词工具.搜索词(文本):
                    放入(词语,序号,权重)
            if (序号+1)%构建块==0:#让出，避免建词表占住调用线程
                time.sleep(0)
        return 引擎

    def 排序(自身,位置表:list,排序:dict,得分:dict)->list:
        '按种类重排位置。相同则保持索引顺序'
        种类=排序['kind']
        if 种类=='index':
            return list(位置表)
        if 种类=='relevance':
            def 相关键(位置:int)->tuple:
                '分数高的在前，分数相同按索引位置'
                return (-(得分.get(位置) or 0),位置)
            return sorted(位置表,key=相关键)
        if 种类=='published' or 种类=='key':
            方向=1 if 排序.get('direction')=='asc' else -1

            def 取值(位置:int)->object:
                '排序值；没有则为 None，排在最后'
                插件=自身.索引['plugins'][位置]
                if 种类=='published':
                    return max(版本['publishTimestamp'] for 版本 in 插件['versions'])
                键表=插件['metadata'].get('sortKeys') or {}
                if 排序['id'] in 键表:
                    return 键表[排序['id']]
                return None

            def 比较键(位置:int)->tuple:
                'None 在后；有值再按方向'
                排序值=取值(位置)
                if 排序值 is None:
                    return (1,0,位置)
                return (0,排序值*方向,位置)

            return sorted(位置表,key=比较键)
        raise ValueError('插件搜索排序方式不认识：'+repr(排序))
