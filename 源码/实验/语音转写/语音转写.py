'具名识别器注册表，消费者先解析再执行'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Any
lazy import threading
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from .类型 import (
    语音提供方标识工具,准备状态,提供方视图,语音选择,语音快照,语音输入,转写结果,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .类型 import 语音提供方

__all__=['语音转写配置','语音转写']


class 语音转写配置(BaseModel):
    '语音转写的部署配置。defaultProvider 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True,arbitrary_types_allowed=True)
    提供方:str=Field(alias='defaultProvider',min_length=1,description='默认识别器名')
    语言:Any=Field('auto',alias='language',description='默认识别语言，可指向实时设置')

class 易失字段工具:
    '插件配置里可能带 get 的易失字段'
    @staticmethod
    def 读取易失(字段:object)->object:
        '插件配置易失字段；有 get 则调，否则当值'
        if hasattr(字段,'get') and callable(字段.get):
            return 字段.get()
        return 字段

class 语音转写(服务):
    '具名识别器注册表，消费者先解析再执行'
    依赖=[]
    Config=语音转写配置

    def __init__(自身,上下文:上下文,配置值:语音转写配置):
        '登记服务并监听易失配置更新'
        super().__init__(上下文,'speechToText')
        自身.上下文=上下文
        自身.配置=配置值
        自身.提供方表={}
        自身.监听者=set()
        纤程=上下文.fiber
        条目=None if 纤程 is None else 纤程.entry
        选项=None if 条目 is None else 条目.options
        if type(选项) is dict:
            自身.条目标识=选项['id'] if 'id' in 选项 else None
        else:
            自身.条目标识=None if 选项 is None else 选项.id
        上下文.监听('loader/volatile-update',自身.通知变化)
        def 拆服务()->可调用:
            '卸掉全部注册'
            def 拆():
                '等已接收工作结清'
                for 注册 in list(自身.提供方表.values()):
                    自身.移除(注册)
                自身.监听者.clear()
            return 拆
        上下文.副作用(拆服务)

    def 登记(自身,提供方:语音提供方)->可调用:
        '重复 id 失败且不替换原注册'
        标识=提供方.信息.标识
        if 标识 in 自身.提供方表:
            raise RuntimeError(f'语音提供方已经登记：{标识}')
        if 提供方.准备 is None:
            def 空退订():
                '无准备订阅'
                return
            退订=空退订
        else:
            退订=提供方.准备.订阅(自身.通知变化)
        注册={'提供方':提供方,'在途':set(),'退订':退订}
        自身.提供方表[标识]=注册
        自身.通知变化()
        def 卸():
            '拒绝新请求并等已接收工作结清'
            return 自身.移除(注册)
        return 卸

    def 移除(自身,注册:dict):
        '幂等卸掉一条注册。当前线程等到已接收工作全部结清后返回'
        标识=注册['提供方'].信息.标识
        if 标识 not in 自身.提供方表 or 自身.提供方表[标识] is not 注册:
            return None
        del 自身.提供方表[标识]
        注册['退订']()
        自身.通知变化()
        for 完成 in list(注册['在途']):
            完成.wait()

    def 列出提供方(自身)->list:
        '按登记顺序给出公开事实'
        结果=[]
        for 注册 in 自身.提供方表.values():
            结果.append(注册['提供方'].信息)
        return 结果

    def 通知变化(自身):
        '通知快照观察者'
        for 监听 in list(自身.监听者):
            监听()

    def 跟随(自身):
        '完整就绪快照；慢读者合并中间进度'
        醒=threading.Event()
        有改动=True
        def 通知():
            '标脏并叫醒'
            nonlocal 有改动
            有改动=True
            醒.set()
        自身.监听者.add(通知)
        try:
            while True:
                if not 有改动:
                    醒.wait()
                醒.clear()
                有改动=False
                yield 自身.获取快照()
        finally:
            自身.监听者.discard(通知)

    def 获取快照(自身)->语音快照:
        '提供方就绪与当前偏好'
        视图=[]
        for 注册 in 自身.提供方表.values():
            提供方=注册['提供方']
            if 提供方.准备 is None:
                态=准备状态('ready')
            else:
                态=提供方.准备.快照()
            信息=提供方.信息
            视图.append(提供方视图(
                信息.标识,信息.名称,信息.位置,信息.语言,态,信息.安装估算,信息.下载源,
            ))
        return 语音快照(
            tuple(视图),
            语音选择(
                语音提供方标识工具.语音提供方标识(易失字段工具.读取易失(自身.配置.提供方)),
                易失字段工具.读取易失(自身.配置.语言),
            ),
        )

    def 配置选择(自身,补丁:选择补丁):
        '把传入字段写入本插件 profile 条目。当前线程写完，随后的实时更新也在返回前做完'
        设置=自身.上下文.获取服务('settings')
        条目=自身.条目标识
        if 设置 is None or 条目 is None:
            raise RuntimeError('语音选择需要设置服务与配置档条目')
        标识=补丁.提供方标识 if 补丁.提供方标识 is not None else 语音提供方标识工具.语音提供方标识(易失字段工具.读取易失(自身.配置.提供方))
        语言=补丁.语言 if 补丁.语言 is not None else 易失字段工具.读取易失(自身.配置.语言)
        自身.选定提供方(标识,语言)
        更新={}
        if 补丁.提供方标识 is not None:
            更新['defaultProvider']=补丁.提供方标识
        if 补丁.语言 is not None:
            更新['language']=补丁.语言
        return 设置.合并用户节(条目,更新)

    def 选定提供方(自身,标识:object,语言:object)->语音提供方:
        '缺失或不支持语言则明确失败'
        if 标识 not in 自身.提供方表:
            raise RuntimeError(f'语音提供方不可用：{标识}')
        注册=自身.提供方表[标识]
        if 语言 not in 注册['提供方'].信息.语言:
            raise RuntimeError(f'语音提供方 {标识} 不支持语言：{语言}')
        return 注册['提供方']

    def 准备(自身,标识:str,选项:dict|None=None):
        '启动或加入提供方拥有的准备任务'
        if 标识 not in 自身.提供方表:
            raise RuntimeError(f'语音提供方不可用：{标识}')
        准备=自身.提供方表[标识]['提供方'].准备
        if 准备 is not None:
            准备.准备(选项)

    def 取消准备(自身,标识:str):
        '显式取消准备。当前线程等到准备任务结清后返回'
        if 标识 not in 自身.提供方表:
            raise RuntimeError(f'语音提供方不可用：{标识}')
        准备=自身.提供方表[标识]['提供方'].准备
        if 准备 is not None:
            return 准备.取消()
        return None

    def 解析(自身,请求:语音请求)->语音规格:
        '套组合默认并钉死已登记提供方'
        标识=请求.提供方标识 if 请求.提供方标识 is not None else 语音提供方标识工具.语音提供方标识(易失字段工具.读取易失(自身.配置.提供方))
        语言=请求.语言 if 请求.语言 is not None else 易失字段工具.读取易失(自身.配置.语言)
        return 语音规格(自身.选定提供方(标识,语言),请求.音频,语言)

    def 转写(自身,规格:语音规格)->转写结果:
        '只走已解析提供方，不回退'
        提供方=规格.提供方
        标识=提供方.信息.标识
        if 标识 not in 自身.提供方表 or 自身.提供方表[标识]['提供方'] is not 提供方:
            raise RuntimeError('已解析的语音提供方已经不在登记表里')
        完成=threading.Event()
        自身.提供方表[标识]['在途'].add(完成)#卸载时要等它
        try:
            结局=提供方.转写(语音输入(规格.音频,规格.语言),None)
            if type(结局) is 转写结果:
                return 结局
            return 转写结果.从原始(结局)
        finally:#无论成败都摘除
            自身.提供方表[标识]['在途'].discard(完成)
            完成.set()


class 语音请求:
    '调用方尚未套默认值的转写请求'
    def __init__(自身,音频:object,提供方标识:str|None=None,语言:str|None=None):
        '录音与可选选择'
        自身.音频=音频
        自身.提供方标识=提供方标识
        自身.语言=语言


class 语音规格:
    '已经钉死提供方的转写规格'
    def __init__(自身,提供方:语音提供方,音频:object,语言:str):
        '提供方、录音与语言'
        自身.提供方=提供方
        自身.音频=音频
        自身.语言=语言


class 选择补丁:
    '用户改过的偏好字段。缺席表示不改'
    def __init__(自身,提供方标识:str|None=None,语言:str|None=None):
        '可选提供方与语言'
        自身.提供方标识=提供方标识
        自身.语言=语言


default=语音转写
