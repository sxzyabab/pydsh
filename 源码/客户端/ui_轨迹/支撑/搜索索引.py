'会话视图本地全文索引：格的身份到检索文本'
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass
lazy from .轨迹预览 import 轨迹预览#有界预览
lazy from .轨迹记录 import 账本格

__all__=['轨迹搜索索引','索引条目']


@dataclass(frozen=True)
class 索引条目:
    '一条记录的源片段与由它算出的检索文本'
    源片段:tuple
    文本:str

    def 匹配(自身,词列:list)->bool:
        '每个查询词都出现在检索文本里'
        for 词项 in 词列:
            if 词项 not in 自身.文本:
                return False
        return True


class 轨迹搜索索引:
    '会话视图本地索引：仅当某条记录的源片段变化时才重解析 Markdown'
    def __init__(自身):
        '初始化条目表与布局引用'
        自身.条目={}#身份到索引条目
        自身.布局列表=None#上次同步的布局引用

    @staticmethod
    def 源片段(回合:object,组名:str,格:账本格)->tuple:
        '按格拼出一份源片段。任一段变了就重算检索文本'
        片段=[
            'between turns' if 回合 is None else 'turn '+str(回合),
            组名,
            格.种类,
            'assistant' if 格.种类=='message' else '',
            格.文本,
            格.预览 or '',
            格.输入详情 or '',
            格.输出详情 or '',
            格.思考详情 or '',
            格.结构详情 or '',
            格.结果 or '',
            格.结果预览 or '',
            格.调用标识 or '',
        ]
        for 块 in tuple(格.源块)+tuple(格.输出块):
            片段.append(块.种类)
            片段.append(块.内容)
            片段.append(块.调用标识 or '')
            片段.append(块.工具名 or '')
            附件=块.图片附件 if 块.图片附件 is not None else 块.文件附件
            片段.append('' if not isinstance(附件,dict) else 附件.get('name') or '')
        for 值 in (格.消息来源,格.提示详情,格.先前提示详情):
            if 值 is None:
                片段.append('')
            else:
                try:
                    片段.append(json.dumps(值,ensure_ascii=False))
                except (TypeError,ValueError):#无法序列化则空串
                    片段.append('')
        return tuple(片段)

    @staticmethod
    def 检索文本(格:账本格,源片段:tuple)->str:
        '源片段、列表预览与结果预览拼成一段小写文本'
        预览=''
        if 格.预览 is not None:
            抽出=轨迹预览.文本(格.预览)
            if 格.文本=='':
                预览=抽出
            elif 抽出=='':
                预览=格.文本 or ''
            else:
                预览=(格.文本 or '')+' · '+抽出
        if 格.结果预览 is None:
            结果预览=格.结果 or ''
        else:
            结果预览=轨迹预览.文本(格.结果预览)
        return '\n'.join(tuple(源片段)+(预览,结果预览)).lower()

    def 更新(自身,布局列表:tuple)->bool:
        '增量同步一份或多份当前轨迹布局切片；布局引用变化时返回真'
        if 自身.布局列表 is 布局列表:
            return False
        自身.布局列表=布局列表
        见过=set()
        for 轮次列 in 布局列表:
            for 轮次 in 轮次列:
                for 组 in 轮次.组列:
                    for 格 in 组.格列:
                        if 格.只请求:
                            continue
                        身份=格.记录身份()
                        片段=轨迹搜索索引.源片段(轮次.回合,组.标题,格)
                        先前=自身.条目.get(身份)
                        if 先前 is not None and 先前.源片段==片段:
                            条目=先前#源没变，不重解析
                        else:
                            条目=索引条目(
                                源片段=片段,
                                文本=轨迹搜索索引.检索文本(格,片段),
                            )
                        自身.条目[身份]=条目
                        见过.add(身份)

        #这一轮没再出现的身份从索引删掉
        for 身份 in list(自身.条目):
            if 身份 not in 见过:
                del 自身.条目[身份]
        return True

    def 搜索(自身,查询:str)->set|None:
        '空格分隔、大小写不敏感；无查询词时为 None'
        词=[项 for 项 in 查询.strip().lower().split() if 项!='']
        if len(词)==0:
            return None
        命中=set()
        for 身份,条目 in 自身.条目.items():
            if 条目.匹配(词):
                命中.add(身份)
        return 命中
