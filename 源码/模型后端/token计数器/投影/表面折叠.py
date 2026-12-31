'测量服务按位置保留的表面。先只读计划，再原地提交，失败时表面保持原样'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查

lazy from ....内核.会话 import 表面查询工具
lazy from ..异常 import 计量错误
lazy from ..计价.计价 import 计价工具
if 仅类型检查:
    from ....内核.会话 import 会话事件

__all__=['计量表面节点','表面令牌计划','表面令牌折叠']


@数据类(frozen=True)
class 计量表面节点:
    '测量缓存里的一个表面节点，附件明细留给路由计价替换'
    序号:int
    启发式令牌:int
    图片结构令牌:int
    文件结构令牌:int
    图片:tuple
    文件:tuple


@数据类(frozen=True)
class 表面令牌计划:
    '一条已计价、尚未写入表面的转移。目标为 None 表示追加，否则是含端下标'
    令牌:int
    增量:int
    节点:计量表面节点
    目标:tuple|None

    @classmethod
    def 计算(类,节点列表:tuple|list,事件:会话事件)->表面令牌计划:
        '校验并计价一条表面事件，不改传入的表面'
        #图片和文件先按结构块计价，真正的请求价格留给路由层
        消息=表面查询工具.事件派生消息(事件)
        if 消息 is None:
            节点=计量表面节点(事件.序号,0,0,0,(),())
        else:
            图片=[]
            文件=[]
            图片令牌=0
            文件令牌=0
            for 内容块 in 消息['content']:
                种类=内容块['type']
                if 种类=='image':
                    图片.append(内容块)
                    图片令牌+=计价工具.结构块(内容块)
                elif 种类=='file':
                    文件.append(内容块['attachment'])
                    文件令牌+=计价工具.结构块(内容块)
            节点=计量表面节点(
                事件.序号,计价工具.消息(消息),图片令牌,文件令牌,tuple(图片),tuple(文件),
            )
        令牌数=节点.启发式令牌
        操作=事件.表面操作
        if 操作=='append':
            return 类(令牌数,令牌数,节点,None)
        #替换两端都要落在当前表面上，否则这条折叠失败
        起点=-1
        终点=-1
        for 下标,表面项 in enumerate(节点列表):
            if 起点==-1 and 表面项.序号==操作['startSeq']:
                起点=下标
            if 终点==-1 and 表面项.序号==操作['endSeq']:
                终点=下标
        if 起点==-1 or 终点==-1 or 起点>终点:
            raise 计量错误(
                f'token 表面：序号 {事件.序号} 的替换范围 {操作["startSeq"]}-{操作["endSeq"]} 不在当前表面'
            )
        去掉=0
        for 表面项 in 节点列表[起点:终点+1]:
            去掉+=表面项.启发式令牌
        return 类(令牌数,令牌数-去掉,节点,(起点,终点))

    def 提交到(自身,节点列表:list):
        '把已校验的计划写入表面。这一步本身不再失败'
        if 自身.目标 is None:
            节点列表.append(自身.节点)
            return
        起点,终点=自身.目标
        节点列表[起点:终点+1]=[自身.节点]


@数据类(frozen=True)
class 表面令牌折叠:
    '一次表面折叠交出的本事件价格、下一节点列表与合计增量'
    令牌:int
    节点:tuple
    增量:int

    @classmethod
    def 折叠(类,节点列表:tuple,事件:会话事件)->表面令牌折叠:
        '计划并复制出下一表面，不改传入的节点列表'
        计划=表面令牌计划.计算(节点列表,事件)
        下一=list(节点列表)
        计划.提交到(下一)
        return 类(计划.令牌,tuple(下一),计划.增量)
