'测试用收件箱。真智能体的收件箱由循环测试架创建'
from __future__ import annotations
lazy from ...内核.智能体 import 下一轮,下一步

__all__=['收件箱桩','占位收件箱']

class 收件箱桩:
    '两队内存收件箱。不写会话，也不发通知'
    def __init__(自身):
        '两队都从空开始'
        自身.队列={下一轮:[],下一步:[]}

    @property
    def 下一轮队列(自身)->list:
        '下一轮待处理'
        return 自身.队列[下一轮]

    @property
    def 下一步队列(自身)->list:
        '下一步待处理'
        return 自身.队列[下一步]

    def 定位(自身,消息身份:object)->tuple|None:
        '找到消息所在的队列和下标。没有则返回 None'
        for 目标 in (下一轮,下一步):
            队列=自身.队列[目标]
            for 下标,消息 in enumerate(队列):
                if 消息['id']==消息身份:
                    return 队列,下标
        return None

    def 清空(自身):
        '清空两队'
        自身.下一步队列.clear()
        自身.下一轮队列.clear()

    def 追加(自身,目标:object,消息:dict):
        '接到队尾'
        自身.队列[目标].append(消息)

    def 前置(自身,目标:object,消息:dict):
        '插到队头'
        自身.队列[目标].insert(0,消息)

    def 替换(自身,消息身份:object,消息:dict)->bool:
        '按身份替换。找不到返回 False'
        位置=自身.定位(消息身份)
        if 位置 is None:
            return False
        队列,下标=位置
        队列[下标]=消息
        return True

    def 移除(自身,消息身份:object)->bool:
        '按身份删除。找不到返回 False'
        位置=自身.定位(消息身份)
        if 位置 is None:
            return False
        队列,下标=位置
        del 队列[下标]
        return True

    def 拼接(自身,目标:object,起点:int,删除数:int,插入:object)->list:
        '从起点删掉一段，再插入。返回被删掉的消息'
        队列=自身.队列[目标]
        移除=队列[起点:起点+删除数]
        队列[起点:起点+删除数]=list(插入)
        return 移除

class 占位收件箱:
    '空队列。任何修改都拒绝'
    def __init__(自身):
        '两队保持为空'
        自身.下一轮队列=[]
        自身.下一步队列=[]

    def 拒绝(自身,*位置参数:object,**关键字参数:object):
        '这个桩不提供收件箱修改'
        raise RuntimeError('此测试智能体不支持收件箱变更')

    清空=拒绝
    追加=拒绝
    前置=拒绝
    替换=拒绝
    移除=拒绝
    拼接=拒绝
