'共享的语音合成注册表：先解析再合成。撤下在调用方线程同步完成，并等别的线程还没取完的那一次取块'
from __future__ import annotations
import threading
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 服务
from ...依赖.schemastery import 字符串字段,字典字段
from .异常 import 服务不可用
from .类型 import (
    码元数,可用性状态,合成提供方视图,合成快照,合成输入,合成规格,合成请求,选择补丁,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['配置','文本转语音']

配置=字典字段(字典结构={
    'defaultProvider':字符串字段(最小长度=1),#决定由哪个已登记提供方说话
    'voice':字符串字段(最小长度=1),#保存的语音偏好；键缺席表示没选过
})

配置.字典结构['voice'].meta={'volatile':True}#loader 按 loader/volatile-update 推送新值

@数据类
class 登记项:
    '一条提供方登记。在途取块按线程记账，撤下时要等别的线程结束'
    提供方:object
    退订:object
    在途:set
    在途锁:object

class 文本转语音(服务):
    '供一个宿主组合里所有合成消费方共用的注册表'
    依赖=[]
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '登记 textToSpeech；配置档条目缺席时不能持久化语音偏好'
        super().__init__(上下文,'textToSpeech')
        自身.上下文=上下文
        自身.配置=配置值 if 配置值 is not None else {}
        if 'defaultProvider' not in 自身.配置:
            raise ValueError('语音合成配置缺少 defaultProvider，启动阶段即拒绝')
        自身.提供方表={}
        自身.观察者=set()
        自身.已拆=False
        插件配置=上下文.纤程.插件配置
        if 插件配置 is None:
            自身.条目标识=None
        elif type(插件配置.选项) is dict and 'id' in 插件配置.选项:
            自身.条目标识=插件配置.选项['id']
        else:
            自身.条目标识=插件配置.选项.id
        上下文.监听('loader/volatile-update',自身.通知变化)
        上下文.副作用(自身.拆除登记,'文本转语音：提供方注册表')

    def 拆除登记(自身)->可调用:
        '交出卸载时撤下全部登记的拆除器'
        def 拆除注册表():
            '先标记已拆，再逐条撤下，最后叫醒仍在跟随的观察者'
            自身.已拆=True
            for 一条登记 in list(自身.提供方表.values()):
                自身.移除(一条登记)
            for 订阅者 in list(自身.观察者):
                订阅者()
            自身.观察者.clear()
        return 拆除注册表

    def 登记(自身,提供方:object)->可调用:
        '登记一个合成器；重复标识失败且不替换原有登记'
        if 自身.已拆:
            raise RuntimeError('语音合成服务已拆除，不能再登记提供方')
        标识=提供方.信息.标识
        if 标识 in 自身.提供方表:
            raise RuntimeError(f'语音合成提供方已登记：{标识}')
        if len(提供方.信息.音色)==0:
            raise RuntimeError(f'语音合成提供方没有列出任何语音：{标识}')
        if 提供方.可用性 is None:
            def 空退订():
                '没有可用性来源，退订是空操作'
                return None
            退订=空退订
        else:
            退订=提供方.可用性.订阅(自身.通知变化)
        新登记=登记项(提供方=提供方,退订=退订,在途=set(),在途锁=threading.Lock())
        自身.提供方表[标识]=新登记
        自身.通知变化()
        def 撤下提供方():
            '幂等撤下这条登记'
            自身.移除(新登记)
        return 撤下提供方

    def 移除(自身,目标登记:登记项):
        '幂等撤下；当前线程等别的线程上还没结束的取块'
        标识=目标登记.提供方.信息.标识
        if 标识 not in 自身.提供方表 or 自身.提供方表[标识] is not 目标登记:
            return None
        del 自身.提供方表[标识]
        目标登记.退订()
        自身.通知变化()
        本线程=threading.get_ident()
        with 目标登记.在途锁:
            等待项=list(目标登记.在途)
        for 完成门,线程 in 等待项:
            if 线程!=本线程:
                完成门.wait()
        return None

    def 通知变化(自身,*_位置参数:object):
        '通知快照观察者；多余参数来自 loader 的易失更新事件'
        for 订阅者 in list(自身.观察者):
            订阅者()

    def 快照(自身)->合成快照:
        '提供方事实、当前可用性与生效语音一起读出'
        视图=[]
        for 一条登记 in list(自身.提供方表.values()):
            提供方=一条登记.提供方
            if 提供方.可用性 is None:
                可用性=可用性状态('ready')
            else:
                可用性=提供方.可用性.快照()
            信息=提供方.信息
            视图.append(合成提供方视图(
                信息.标识,信息.名称,信息.位置,信息.音频,信息.最大码元,信息.音色,
                可用性,自身.计算生效语音(提供方),
            ))
        return 合成快照(tuple(视图),自身.配置['defaultProvider'])

    def 计算生效语音(自身,提供方:object)->str:
        '保存的语音仍在列表里就用它，否则用列表第一个：提供方被换掉后偏好自然失效'
        保存值=None
        if 'voice' in 自身.配置:
            保存值=自身.配置['voice']
            if not isinstance(保存值,(str,type(None))):
                保存值=保存值.get()#易失单元格：每次生成快照都取当前值
        if 保存值 is not None and 保存值 in 提供方.信息.音色:
            return 保存值
        return 提供方.信息.音色[0]

    def 选定提供方(自身)->object:
        '配置的提供方没登记就是分类失败'
        标识=自身.配置['defaultProvider']
        if 标识 not in 自身.提供方表:
            raise 服务不可用(f'语音合成提供方不可用：{标识}')
        return 自身.提供方表[标识].提供方

    def 校验并交回语音(自身,提供方:object,语音:str)->str:
        '提供方没列的语音不可能来自任何可选项，拒绝而不是回退'
        if 语音 not in 提供方.信息.音色:
            raise ValueError(f'语音合成提供方 {提供方.信息.标识} 不提供语音 {语音}')
        return 语音

    def 配置选择(自身,补丁:选择补丁)->object:
        '把语音偏好写进本插件的配置档条目'
        设置=自身.上下文.获取服务('settings')
        条目=自身.条目标识
        if 设置 is None or 条目 is None:
            raise RuntimeError('语音合成选择需要设置服务与一条配置档条目')
        提供方=自身.选定提供方()
        return 设置.合并用户节(条目,{'voice':自身.校验并交回语音(提供方,补丁.音色)})

    def 解析(自身,请求:合成请求)->合成规格:
        '套上配置的提供方与保存的语音，钉死提供方实例'
        提供方=自身.选定提供方()
        上限=提供方.信息.最大码元
        码元长度=码元数(请求.文本)#上限按 UTF-16 码元声明
        if 码元长度>上限:
            raise ValueError(
                f'语音合成提供方 {提供方.信息.标识} 最多接受 {上限} 个 UTF-16 码元，收到 {码元长度}')
        if 请求.音色 is not None:
            语音=自身.校验并交回语音(提供方,请求.音色)
        else:
            语音=自身.计算生效语音(提供方)
        return 合成规格(提供方,请求.文本,语音)

    def 合成(自身,规格:合成规格):
        '只走规格里的那个提供方；登记被换掉就拒绝，不把文本送去别处'
        提供方=规格.提供方
        标识=提供方.信息.标识
        if 标识 not in 自身.提供方表 or 自身.提供方表[标识].提供方 is not 提供方:
            raise ValueError('已解析的语音合成提供方已不在登记表里')
        块迭代=iter(提供方.合成(合成输入(规格.文本,规格.音色)))
        return 自身.记账合成(自身.提供方表[标识],标识,块迭代)

    def 记账合成(自身,一条登记:登记项,标识:str,块迭代:object):
        '每次取块前后记账；没人拉的流不占提供方调用，撤下只等正在取的那一次'
        try:
            while True:
                if 标识 not in 自身.提供方表 or 自身.提供方表[标识] is not 一条登记:
                    raise ValueError('已解析的语音合成提供方已不在登记表里')
                完成门=threading.Event()
                在途项=(完成门,threading.get_ident())
                with 一条登记.在途锁:
                    一条登记.在途.add(在途项)
                try:
                    音频块=next(块迭代)
                except StopIteration:
                    return
                finally:
                    with 一条登记.在途锁:
                        一条登记.在途.discard(在途项)
                    完成门.set()
                yield 音频块
        finally:
            块迭代.close()

    def 跟随(自身):
        '完整快照流；跟不上只收到最新一份，服务拆除后结束'
        有改动=True
        唤醒=threading.Event()
        def 订阅者():
            '标脏并叫醒等待方'
            nonlocal 有改动
            有改动=True
            唤醒.set()
        自身.观察者.add(订阅者)
        try:
            while True:
                if not 有改动:
                    唤醒.wait()
                    唤醒.clear()
                if 自身.已拆:
                    return
                有改动=False
                yield 自身.快照()
        finally:
            自身.观察者.discard(订阅者)

default=文本转语音
