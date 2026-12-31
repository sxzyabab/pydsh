'一条消息反馈。评注和类别可以缺席'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
__all__=['消息反馈评价','消息反馈项']

消息反馈评价=('positive','negative')

@数据类
class 消息反馈项:
    '一条当前反馈。版本只用于比较，每次实质修改都会换新。评注按校验后的原文保存'
    消息标识:str
    评价:str
    版本:str
    创建毫秒:int
    更新毫秒:int
    评注:str=None
    类别:str=None

    def 成字典(自身)->dict:
        '线上条目。缺席的评注和类别不写键'
        载荷={
            'messageId':自身.消息标识,
            'rating':自身.评价,
            'version':自身.版本,
            'createdAt':自身.创建毫秒,
            'updatedAt':自身.更新毫秒,}
        if 自身.评注 is not None:
            载荷['note']=自身.评注
        if 自身.类别 is not None:
            载荷['category']=自身.类别
        return 载荷
