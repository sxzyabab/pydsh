'会话日志里的时间线记录。这些字典跨过会话投影，按线路读写，不改成对象'
from __future__ import annotations
from collections.abc import Callable as 可调用
import json,re,uuid
from ..异常 import 记录无效

__all__=[
    '状态表','优先级表','进度分段','检查点字节','记录工具',
]

编码=json.dumps
状态表=('pending','active','paused','blocked','done','retired')
优先级表=('P0','P1','P2','P3')
进度分段=('done','active','pending','blocked')
检查点字节=2*1024*1024
笔记旧式=re.compile(r'^note-[0-9a-f]{16}\Z')
时间上限=8640000000000000


class 记录工具:
    '标识生成、线路比较与记录字段校验原语'
    @staticmethod
    def 新建标识(种类:str,十六进制:str|None=None)->str:
        '对齐任务作业的标识。调用方给了摘要时，重试新建同一棵树'
        if 十六进制 is None:
            十六进制=uuid.uuid4().hex
        return 种类+'-'+十六进制[:16]

    @staticmethod
    def 同样(甲:object,乙:object)->bool:
        '用同一套键序比较两份线路值。历史只在语义变了时追加'
        return 编码(甲,ensure_ascii=False,sort_keys=True)==编码(
            乙,ensure_ascii=False,sort_keys=True)

    @staticmethod
    def 尝试(校验:可调用,值:object)->object|None:
        '回放遇到坏记录就当没这条。写入路径仍走会抛错的校验'
        try:
            return 校验(值)
        except 记录无效:
            return None

    @staticmethod
    def 校验对象(值:object,必填:list,可选:tuple=())->dict:
        '线路对象。未知键拒绝，缺必填键拒绝'
        if not isinstance(值,dict):
            raise 记录无效('期望对象')
        允许=set(必填)
        for 键 in 可选:
            允许.add(键)
        for 键 in 值:
            if 键 not in 允许:
                raise 记录无效('有未知字段 '+键)
        for 键 in 必填:
            if 键 not in 值:
                raise 记录无效('缺少字段 '+键)
        return 值

    @staticmethod
    def 校验只含键(值:dict,键表:object):
        '目标对象不能多带字段'
        for 键 in 值:
            if 键 not in 键表:
                raise 记录无效('目标有未知字段')

    @staticmethod
    def 校验标识(值:object)->str:
        '去空白后 1 到 80 字'
        if not isinstance(值,str):
            raise 记录无效('标识必须是字符串')
        文本=值.strip()
        if len(文本)<1 or len(文本)>80:
            raise 记录无效('标识长度必须在 1 到 80')
        return 文本

    @staticmethod
    def 校验文本(值:object,上限:int)->str:
        '可空字符串按空串收下，长度有上限'
        if not isinstance(值,str) or len(值)>上限:
            raise 记录无效('文本长度超出 '+str(上限))
        return 值

    @staticmethod
    def 校验文本长度(值:object,下限:int,上限:int)->str:
        '不去空白的长度'
        if not isinstance(值,str) or len(值)<下限 or len(值)>上限:
            raise 记录无效('文本长度不在范围内')
        return 值

    @staticmethod
    def 校验去空白(值:object,下限:int,上限:int)->str:
        '先去掉两端空白再量长度'
        if not isinstance(值,str):
            raise 记录无效('必须是字符串')
        文本=值.strip()
        if len(文本)<下限 or len(文本)>上限:
            raise 记录无效('文本长度不在范围内')
        return 文本

    @staticmethod
    def 校验可空文本(值:object,上限:int)->str|None:
        '空表示没有分支名'
        if 值 is None:
            return None
        return 记录工具.校验文本(值,上限)

    @staticmethod
    def 校验必须文本(值:object)->str:
        '非空字符串，不去空白'
        if not isinstance(值,str) or len(值)<1:
            raise 记录无效('必须是非空字符串')
        return 值

    @staticmethod
    def 校验句子表(值:object,下限:int,上限:int)->list:
        '摘要里的一行一句，每句 1 到 600 字'
        if not isinstance(值,list) or len(值)<下限 or len(值)>上限:
            raise 记录无效('句子数量超出范围')
        结果=[]
        for 项 in 值:
            结果.append(记录工具.校验去空白(项,1,600))
        return 结果

    @staticmethod
    def 是数(值:object)->bool:
        '拒绝布尔。布尔在 Python 里也是 int'
        return not isinstance(值,bool) and isinstance(值,(int,float))

    @staticmethod
    def 校验数(值:object)->int|float:
        '有限数'
        if not 记录工具.是数(值):
            raise 记录无效('必须是数')
        return 值

    @staticmethod
    def 校验非负数(值:object)->int|float:
        '零和正数'
        数=记录工具.校验数(值)
        if 数<0:
            raise 记录无效('不能为负')
        return 数

    @staticmethod
    def 校验正数(值:object)->int|float:
        '大于零'
        数=记录工具.校验数(值)
        if 数<=0:
            raise 记录无效('必须大于零')
        return 数

    @staticmethod
    def 校验非负或空(值:object)->int|float|None:
        '剩余工作可以还不知道'
        if 值 is None:
            return None
        return 记录工具.校验非负数(值)

    @staticmethod
    def 校验比例(值:object)->int|float:
        '0 到 1'
        数=记录工具.校验数(值)
        if 数<0 or 数>1:
            raise 记录无效('比例必须在 0 到 1')
        return 数

    @staticmethod
    def 校验可空比例(值:object)->int|float|None:
        '第一次编辑没有先前进度'
        if 值 is None:
            return None
        return 记录工具.校验比例(值)

    @staticmethod
    def 校验非负整数(值:object)->int:
        '非负整数，拒绝布尔和小数'
        if isinstance(值,bool) or not isinstance(值,int) or 值<0:
            raise 记录无效('必须是非负整数')
        return 值

    @staticmethod
    def 校验正整数(值:object,上限:int)->int:
        '正整数且不超过上限'
        if isinstance(值,bool) or not isinstance(值,int) or 值<1 or 值>上限:
            raise 记录无效('整数超出范围')
        return 值

    @staticmethod
    def 校验整数范围(值:object,下限:int,上限:int)->int:
        '闭区间整数'
        if isinstance(值,bool) or not isinstance(值,int) or 值<下限 or 值>上限:
            raise 记录无效('整数超出范围')
        return 值

    @staticmethod
    def 校验版本(数据:dict):
        '插件记录版本固定为 1'
        if 数据.get('version')!=1:
            raise 记录无效('记录版本必须是 1')
