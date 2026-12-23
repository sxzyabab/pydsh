'子智能体管理器的投递面：父到子、子到父、冷恢复与消息提交'
from __future__ import annotations
from collections.abc import Callable as 可调用
from ....模型后端.llm import 内容投影工具,标识构造工具,消息工具
from .激活操作 import 激活工具
from ..派生.描述符播种 import 子智能体消息
from ..描述符.描述符 import 子智能体描述符工具,可续运行子智能体描述符数据
from ..派生.子体 import 子体组合
from ..异常 import (
    子智能体激活关闭中, 子智能体不可恢复, 子智能体输入已关闭,
    子智能体父体不可用, 子智能体无权, 子智能体错误,
)
from .管理器数据 import 物化输入, 门闩工具, 会话头工具,驻留激活

__all__=['管理器投递面']

class 管理器投递面:
    '消息投递与冷恢复'

    def 发送消息(自身,发送方:object,目标标识:str,内容:object,选项:dict)->object:
        '把模型撰写的消息投到直接父或直接可续运行子'
        if 自身._上下文.agents.获取(发送方.id) is not 发送方:
            raise 子智能体无权('投递消息需要那个仍在活动的精确发送方智能体')
        自身._断言准入(发送方)
        发送方激活=自身._驻留.get(发送方.id)
        if 发送方激活 is not None and 发送方激活.种类=='local' and 发送方激活.句柄.智能体 is 发送方 and 发送方激活.父智能体.id==目标标识:
            return 自身._发给父(发送方激活,发送方,内容)
        if 会话头工具.取(发送方.session.header,'parentSession')==目标标识:
            raise 子智能体无权(
                '智能体 "'+str(发送方.id)+'" 不是常驻可续跑子体，不能向父体 "'+str(目标标识)+'" 发送',
            )
        return 自身._投递到子(发送方,目标标识,内容,{'delivery':'steer'})

    def 排队提示(自身,父智能体:object,子标识:str,内容:object,来源:dict)->str:
        '把人类提示排成直接子的独立回合'
        return 自身._投递到子(父智能体,子标识,内容,{'source':来源,'delivery':'queue'})

    def 转向提示(自身,父智能体:object,子标识:str,内容:object,来源:dict)->str:
        '把宿主提示转到直接可续运行子的最近一步'
        return 自身._投递到子(父智能体,子标识,内容,{'source':来源,'delivery':'steer'})

    def _投递(自身,激活:驻留激活,消息:dict,投递:str):
        '在拆除开始前同步接受本地输入'
        if 激活.关闭中 is not None:
            raise 子智能体激活关闭中('子智能体激活正在拆除；消息未被接受')
        本地=激活工具.要求本地激活(激活)
        结构化=本地.结构化
        if 结构化 is not None and 结构化.接受输入() is False:
            raise 子智能体输入已关闭('子智能体正在提交或已经提交结构化结果；消息未被接受')
        if 投递=='steer':
            本地.句柄.智能体.转向(消息)
        else:
            本地.句柄.智能体.后续(消息)

    def _醒着发送(自身,父智能体:object,消息:dict,投递:str):
        '驻留父走激活投递，否则直接投到智能体'
        父激活=自身._驻留.get(父智能体.id)
        if 父激活 is not None and 激活工具.激活智能体(父激活) is 父智能体:
            try:
                自身._投递(父激活,消息,投递)
            finally:
                自身._唤醒(父激活)
            return
        if 投递=='steer':
            父智能体.转向(消息)
        else:
            父智能体.后续(消息)

    def _投递到子(自身,父智能体:object,子标识:str,内容:object,选项:dict)->str:
        '父发起的投递：驻留或冷恢复。返回消息 id'
        自身._断言准入(父智能体)
        释放=自身._持有所有权(父智能体,子标识)
        try:
            return 自身._投递后续(父智能体,子标识,内容,选项)
        finally:
            释放()

    def _投递后续(自身,父智能体:object,子标识:str,内容:object,选项:dict)->str:
        '持有之下的投递循环。返回消息 id'
        while True:
            def 临界()->str|None:
                '返回消息 id，或 None 表示要重试'
                激活=自身._驻留.get(子标识)
                if 激活 is None:
                    return 自身._冷恢复(父智能体,子标识,内容,选项)
                激活工具.要求本地激活(激活)
                拆除中=激活.关闭中
                if 拆除中 is not None:
                    门闩工具.读下(拆除中)
                    return None
                if 内容投影工具.内容含图片(内容):
                    自身._断言能收图片(激活工具.要求本地激活(激活).句柄.智能体)
                if 激活.关闭中 is not None:
                    门闩工具.读下(激活.关闭中)
                    return None
                消息标识=自身._提交已接受(激活,内容,选项,父智能体)
                自身._宣布(激活)
                return 消息标识
            活=自身._锁.运行(子标识,临界)
            if 活 is not None:
                return 活
            自身._断言准入(父智能体)

    def _发给父(自身,激活:驻留激活,发送方:object,内容:object)->object:
        '驻留可续运行子把消息发给活着的直接父'
        if 激活.关闭中 is not None:
            raise 子智能体激活关闭中(
                '子智能体 "'+str(发送方.id)+'" 的激活正在拆除；消息没有送达',
            )
        父智能体=自身._上下文.agents.获取(激活.父智能体.id)
        if 父智能体 is not 激活.父智能体:
            raise 子智能体父体不可用('直接父体不在活动中；消息没有送达')
        消息=子智能体消息.创建智能体消息(发送方,内容)
        自身._发送智能体消息(父智能体,消息)
        return 消息['id']

    def _发送智能体消息(自身,父智能体:object,消息:dict):
        '发送智能体消息时只翻译目标自己的拒绝'
        try:
            自身._醒着发送(父智能体,消息,'steer')
        except BaseException as 错误:
            raise 子智能体父体不可用('直接父体不在活动中；消息没有送达',原因=错误)

    def _冷恢复(自身,父智能体:object,子标识:str,内容:object,选项:dict)->str:
        '从持久化描述符冷恢复子体并提交等待中的回合。返回消息 id'
        #读不到观察就不可恢复
        try:
            查询=自身._要求会话查询()
            观察=查询.observeSession(子标识)
        except BaseException as 错误:
            raise 子智能体不可恢复('子智能体 "'+str(子标识)+'" 不可用',原因=错误)
        #不是可续运行描述符就拒绝，并关掉观察
        try:
            自身._断言准入(父智能体)
            自身._授权谱系(父智能体,子标识,会话头工具.取(观察.会话头,'parentSession'))
            事件=观察.事件
            继承=观察.继承事件数
            描述符=子智能体描述符工具.还原(事件[继承:])
            if not isinstance(描述符,可续运行子智能体描述符数据):
                raise 子智能体不可恢复(
                    '子智能体 "'+str(子标识)+'" 没有受支持的续跑状态，不能恢复；请另选目标',
                )
            智能体选项={}
            if 描述符.智能体提供方 is not None:
                智能体选项['provider']=描述符.智能体提供方
            if 描述符.智能体模型 is not None:
                智能体选项['model']=描述符.智能体模型
            if 描述符.推理力度 is not None:
                智能体选项['reasoningEffort']=标识构造工具.推理力度标识(描述符.推理力度)
        except BaseException:
            观察.关闭()
            raise
        观察.关闭()
        #物化失败时，缝内错误原样抛，其余包成不可恢复
        try:
            激活=自身._物化(物化输入(
                'local',子标识,父智能体,描述符.提供方,
                智能体选项=智能体选项,
                组合=子体组合(
                    描述符.人设,
                    描述符.过滤,
                ),
            ))
        except BaseException as 错误:
            if isinstance(错误,子智能体错误):
                raise 错误
            raise 子智能体不可恢复('子智能体 "'+str(子标识)+'" 不可用',原因=错误)
        return 自身._提交已物化(激活,内容,选项,父智能体)

    def _提交已物化(自身,激活:驻留激活,内容:object,选项:dict,父智能体:object,提交:可调用|None=None)->str:
        '接受已物化的子，提交创建事实，失败则释放。返回消息 id'
        if 内容投影工具.内容含图片(内容):
            自身._断言能收图片(激活工具.要求本地激活(激活).句柄.智能体)
        try:
            if 激活.关闭中 is not None:
                raise 子智能体激活关闭中('子智能体 "'+str(激活.子标识)+'" 正在关闭')
            消息标识=自身._提交已接受(激活,内容,选项,父智能体)
            if 提交 is not None:
                提交()
            自身._宣布(激活)
            return 消息标识
        except BaseException as 错误:
            try:
                自身.拆除(激活)
            except BaseException as 清理错误:#拆除也失败只记警告，原错继续抛
                自身._上下文.日志.警告(
                    '子智能体续跑：接纳或名录追加失败后的释放也失败了：'+str(清理错误),
                )
            raise 错误

    def _提交已接受(自身,激活:驻留激活,内容:object,选项:dict,父智能体:object)->str:
        '在最后一道同步准入上建造并提交消息'
        if 'source' not in 选项 or 选项['source'] is None:
            消息=子智能体消息.创建智能体消息(父智能体,内容)
        else:
            消息=消息工具.创建用户消息({'content':内容,'source':选项['source']})
        自身._断言准入(父智能体)
        自身._授权谱系(父智能体,激活.子标识,激活.父智能体.id)
        自身._取得所有权(父智能体,激活.子标识)
        try:
            自身._投递(激活,消息,选项['delivery'])
        finally:
            自身._唤醒(激活)
        return 消息['id']
