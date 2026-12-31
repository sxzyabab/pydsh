'子智能体管理器的准入面：身份占用、所有权持有、谱系授权与关闭范围'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os
lazy from ....基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from .激活操作 import 激活池, 激活工具
lazy from ..描述符.名录 import 名录名字, 名录状态工具
lazy from ..异常 import (
    子智能体激活关闭中,子智能体正在排空,子智能体无权,子智能体已存在,
    子智能体持久化不可用,子智能体续跑不可用,子智能体不支持图片,
)
lazy from .管理器数据 import 关闭范围, 门闩工具, 会话头工具,驻留激活
lazy from ..类型.类型 import 子智能体启动请求
lazy from ..描述符.名录 import 名字占位

__all__=['管理器准入面']

class 管理器准入面:
    '准入判断、所有权与谱系'

    def _断言子标识可用(自身,子标识:str):
        '拒绝已被活智能体或会话占用的子身份'
        会话表=自身._上下文.获取服务('sessions')
        会话占用=会话表 is not None and 会话表.获取(子标识) is not None
        if 子标识 in 自身._驻留 or 自身._上下文.agents.获取(子标识) is not None or 会话占用:
            raise 子智能体已存在('子智能体 "'+str(子标识)+'" 已经存在')

    def _持有所有权(自身,父智能体:object,子标识:str)->可调用:
        '在可续运行父的拥有集里预登记，避免父在子还在建立时结算'
        父激活=自身._驻留.get(父智能体.id)
        if 父激活 is None or 激活工具.激活智能体(父激活) is not 父智能体:
            return 自身._空释放
        if 父激活.关闭中 is not None:
            raise 子智能体激活关闭中(
                '子智能体的父体 "'+str(父智能体.id)+'" 正在拆除；子体没有建立',
            )
        if 子标识 in 父激活.拥有的子:
            return 自身._空释放
        父激活.拥有的子.add(子标识)
        def 释放():
            '失败路径只拿掉本次加上、且还没有活激活的持有'
            活=自身._驻留.get(子标识)
            if 活 is not None and 活.关闭中 is None:
                return
            if 子标识 in 父激活.拥有的子:
                父激活.拥有的子.discard(子标识)
                自身._唤醒(父激活)
        return 释放

    def _断言准入(自身,智能体:object):
        '管理器或这条精确父树开始排空后拒绝新准入'
        关闭=自身._关闭拆除于(智能体)
        if 关闭 is None:
            return
        if 关闭=='manager':
            文案='子智能体正在排空；该操作未被接纳'
        else:
            文案='父体 "'+str(关闭.id)+'" 之下的子智能体正在排空；该操作未被接纳'
        raise 子智能体正在排空(文案)

    def _授权谱系(自身,父智能体:object,子标识:str,父会话:object):
        '按耐久直接父谱系授权'
        自身._断言活父(父智能体,子标识)
        if 父会话!=父智能体.id:
            raise 子智能体无权('子智能体 "'+str(子标识)+'" 属于另一个父会话')

    def _断言活父(自身,父智能体:object,子标识:str):
        '注册表条目变了就拒绝父权威'
        if 自身._上下文.agents.获取(父智能体.id) is not 父智能体:
            raise 子智能体无权('向子智能体 "'+str(子标识)+'" 投递需要那个仍在活动的精确父智能体')

    def _关闭成员(自身,根智能体:object)->set:
        '一个精确排空根保留的成员集'
        现有=自身._关闭中的范围.get(id(根智能体))
        if 现有 is not None:
            return 现有.成员
        成员=set()
        自身._关闭中的范围[id(根智能体)]=关闭范围(根智能体,成员)
        return 成员

    def _活谱系(自身,智能体:object)->frozenset:
        '向上收集仍能解析的父链，只留 id，不留智能体'
        谱系={智能体.id}
        父会话=会话头工具.取(智能体.session.header,'parentSession')
        while 父会话 is not None:
            父智能体=自身._上下文.agents.获取(父会话)
            if 父智能体 is None or 父智能体.id in 谱系:
                break
            谱系.add(父智能体.id)
            父会话=会话头工具.取(父智能体.session.header,'parentSession')
        return frozenset(谱系)

    def _关闭拆除于(自身,智能体:object)->object:
        '关闭这条谱系可续运行准入的那次拆除'
        if 自身._排空中:
            return 'manager'
        谱系=自身._活谱系(智能体)
        for 记录 in 自身._关闭中的范围.values():
            if 智能体.id in 记录.成员 or 记录.根激活.id in 谱系:
                return 记录.根激活
        return None

    def _根池于(自身,父智能体:object)->激活池:
        '根的池只解析一次，挂在父的内部数据上'
        池=获取内部数据(父智能体,自身._根池键,None)
        if 池 is None:
            池=激活池()
            设置内部数据(父智能体,自身._根池键,池)
        return 池

    def _预留名字(自身,父智能体:object,请求名:str|None=None)->名字占位:
        '对照父目录里已提交的名字，占住一个兄弟名'
        投影=自身._上下文.获取服务('sessionProjections',False)
        提交过的名字=set()
        if 投影 is not None:
            状态=投影.状态(父智能体.session,'subagentCatalog')
            if isinstance(状态,dict):
                提交过的名字=名录名字(名录状态工具.名录条目于状态(状态))
        return 自身._名字预留.预留(父智能体,提交过的名字,请求名)

    def _解析目录(自身,请求:子智能体启动请求)->str:
        '在父仍拥有启动时捕获显式或继承的目录'
        显式=请求.工作目录
        if 显式 is not None and os.path.isabs(显式):
            return 显式
        父目录=自身._上下文.workingDirectory.确保目录(请求.父智能体)
        相对='.' if 显式 is None else 显式
        return os.path.abspath(os.path.join(父目录,相对))

    def _取得所有权(自身,父智能体:object,子标识:str):
        '把子登记进受管父的拥有集'
        父激活=自身._驻留.get(父智能体.id)
        if 父激活 is None:
            return
        if 父激活.关闭中 is not None:
            raise 子智能体激活关闭中(
                '子智能体的父体 "'+str(父智能体.id)+'" 正在拆除；子体没有建立',
            )
        父激活.拥有的子.add(子标识)
        自身._唤醒(父激活)

    def _放开所有权(自身,子标识:str):
        '从活主人的集合里拿掉这个子'
        for 候选 in list(自身._驻留.values()):
            if 子标识 in 候选.拥有的子:
                候选.拥有的子.discard(子标识)
                自身._唤醒(候选)

    def _唤醒(自身,激活:驻留激活):
        '让结算观察再检查驻留'
        if 激活.种类=='external':#外部没有 poke
            return
        门闩工具.写入(激活.刷新门闩)
        激活.刷新门闩=门闩工具.新门闩()

    def _要求持久化(自身)->object:
        '可续运行子体必须有持久化'
        持久化=自身._上下文.获取服务('sessionPersistence')
        if 持久化 is None:
            raise 子智能体持久化不可用(
                '可续跑子智能体需要会话持久化（请加载 dsh-session-persistence 后端）',
            )
        return 持久化

    def _要求会话查询(自身)->object:
        '冷观察要用会话查询'
        查询=自身._上下文.获取服务('sessionQuery')
        if 查询 is None:
            raise 子智能体续跑不可用(
                '可续跑子智能体需要会话查询（请加载 @deepseek-ai/dsh-session-query）',
            )
        return 查询

    def _断言能收图片(自身,智能体:object):
        '固定模型不收图片时拒绝'
        #没有固定路由或没有语言模型时，交给投影决定
        选项=智能体.options
        提供方=选项['provider'] if 'provider' in 选项 else None
        模型=选项['model'] if 'model' in 选项 else None
        if 提供方 is None or 模型 is None:
            return
        语言模型=自身._上下文.获取服务('llm')
        if 语言模型 is None:
            return
        信息=语言模型.解析模型信息(提供方,模型)
        模态=信息.输入模态
        if 模态 is not None and 'image' not in 模态:
            raise 子智能体不支持图片('模型 "'+str(模型)+'" 不支持图片输入。')
