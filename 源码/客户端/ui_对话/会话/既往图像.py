'会话范围内的耐久图片地址缓存'
from __future__ import annotations
lazy import base64
lazy import weakref#按会话绑定身份弱引用
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 对话错误
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话存储

__all__=['既往图像缓存']


class 既往图像缓存:
    '同一会话里的目标共用一次读取和同一个数据地址'
    def __init__(自身,上下文:上下文,会话面:会话存储):
        '纤程结束时清掉缓存'
        自身.会话面=会话面
        自身.条目=weakref.WeakKeyDictionary()#会话绑定到附件表。绑定一死条目跟着消失，不会因 id 复用串到别的会话
        自身.已拆=False
        def 清理()->可调用:
            '拆掉全部条目'
            def 拆():
                '标记已拆并清空'
                自身.拆掉()
            return 拆
        上下文.effect(清理,'ui-conversation historical image cache')

    def 解析(自身,会话标识:str,附件:dict)->str:
        '读耐久字节并做成可显示的地址'
        if 自身.已拆:
            raise 对话错误('ui-conversation image cache is disposed')
        绑定=自身.会话面.binding(会话标识)
        if 绑定 is None:
            raise 对话错误('ui-conversation: unknown session "'+str(会话标识)+'"')
        键=附件['attachmentId']
        表=自身.条目.get(绑定)
        if 表 is None:
            表={}
            自身.条目[绑定]=表
        已有=表.get(键)
        if 已有 is not None:
            return 已有
        读出=绑定.session.readAttachment(键)
        媒体=读出.引用.媒体类型
        编码=base64.b64encode(读出.数据).decode('ascii')
        地址='data:'+媒体+';base64,'+编码
        表[键]=地址
        return 地址

    def 窥视(自身,会话标识:str,附件:dict)->str|None:
        '有缓存才返回，不发起读取'
        绑定=自身.会话面.binding(会话标识)
        if 绑定 is None:
            return None
        表=自身.条目.get(绑定)
        if 表 is None:
            return None
        return 表.get(附件['attachmentId'])

    def 播种(自身,会话标识:str,附件:dict,地址:str)->bool:
        '先收下预览。已有条目就不再抢'
        if 自身.已拆:
            return False
        绑定=自身.会话面.binding(会话标识)
        if 绑定 is None:
            return False
        表=自身.条目.get(绑定)
        if 表 is None:
            表={}
            自身.条目[绑定]=表
        键=附件['attachmentId']
        if 键 in 表:
            return False
        表[键]=地址
        return True

    def 拆掉(自身):
        '清空缓存。数据地址不需要撤销，blob 地址随页面卸载回收'
        if 自身.已拆:
            return
        自身.已拆=True
        自身.条目.clear()
