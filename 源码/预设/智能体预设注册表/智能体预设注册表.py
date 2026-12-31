"""YAML 声明的智能体预设，以及现场智能体各自持留的那一份修订。
每条声明在作用域里装一棵内存加载器树，最后一个引用释放时才拆掉。
"""
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.include import 写出yaml配置
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ...依赖.cordis import 服务
lazy from ...内核.作用域 import (
    作用域,上下文作用域标签,作用域父链,作用域父绑定,
)
lazy from . import 异常,预设,会话,定义,展示,挂载,组合清单
lazy from .异常 import (
    预设注册表错误,
    未知预设,
    预设已锁定错误,
    预设无效错误,
)
lazy from .预设 import 预设注册表配置
lazy from .会话 import 智能体预设投影定义
lazy from .定义 import 插件行校验工具
lazy from .组合清单 import 声明行清单,挂载行清单,活动模块清单
lazy from .挂载 import (
    预设挂载,按纤程取服务,挂载审计工具,纤程归属工具,挂载预设,
)
lazy from .类型 import (
    智能体预设信息,世代,定义,作用域绑定,预设排序键,
    预设声明,注册表配置,预设名册行,预设名册,预设文档,预设组合,组合检查,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '包名','配置','智能体预设信息',
    '智能体预设投影定义','插件行校验工具','智能体预设插件',
    '异常','预设','会话','定义','展示','挂载','组合清单',
]

包名='@deepseek-ai/dsh-agent-preset-registry'

@数据类(frozen=True)
class 作用域租约:
    '冷记录读完前持留的一版预设。拆除放掉引用'
    作用域键:object
    拆除:object

class 智能体预设插件(服务):
    'YAML 声明的预设与智能体持留的修订'
    依赖=['加载器','sessionProjections']#加载器服务在本仓登记名是 加载器，不是 loader
    Config=预设注册表配置

    def __init__(自身,上下文:上下文,配置值:预设注册表配置):
        '登记投影，并把会话里记录的选中转发成进程事件'
        super().__init__(上下文,'agentPresets')
        自身.配置=注册表配置(配置值.default,配置值.selectedDefault)
        自身._拥有=上下文
        自身._定义表={}
        自身._世代表={}
        自身._绑定表={}
        自身._选择锁=threading.RLock()#换预设会装树并广播，进程内串行；可重入是因为广播里的观察者可能再选
        上下文.sessionProjections.登记(智能体预设投影定义)
        上下文.监听('session/event',自身._转发选中)

    def _转发选中(自身,派发对象:object,会话:object,事件:object):
        '把会话里记录的预设选中扇出成进程事件'
        if 事件.类型!='agent-preset/selected':
            return
        自身._拥有.广播('agent-preset/selected',会话.id,事件.数据['agentPreset'])

    @property
    def 默认标识(自身)->str:
        '随后创建的会话使用的默认预设：用户设的覆盖部署默认'
        if 自身.配置.选定默认 is not None:
            return 自身.配置.选定默认
        if 自身.配置.默认 is None:
            raise 预设注册表错误('注册表配置缺少 default：调用方没指名预设时必须有部署默认')
        return 自身.配置.默认

    def 注册预设(自身,定义值:预设声明)->可调用:
        '登记一条声明并立即激活，返回注销器。激活失败只留在名册诊断里'
        声明=定义值
        标识=声明.标识
        if 标识.strip()=='':
            raise 预设注册表错误('预设标识不得为空')
        if 标识 in 自身._定义表:
            raise 预设注册表错误(f'重复的智能体预设: {标识}')
        记录=定义(声明,自身.ctx)
        自身._定义表[标识]=记录
        自身._激活(记录)
        已注销=False

        def 注销():
            '摘掉声明，并退役不再有人用的世代'
            nonlocal 已注销
            if 已注销:
                return
            已注销=True
            自身._定义表.pop(标识,None)
            if 记录.世代 is not None:
                记录.世代.已退役=True
                自身._收集(记录.世代)

        return 注销

    def _激活(自身,记录:定义):
        '在注册表作用域下装一棵修订'
        键=object()
        作用域对象=作用域.创建(自身._拥有,键)
        try:
            问题=插件行校验工具.查找插件行问题(记录.配置.插件列表)
            if 问题 is not None:
                raise 预设注册表错误(问题)
            声明上下文=记录.上下文
            子上下文=作用域对象.上下文.扩展({'基准网址':声明上下文.基准网址})
            挂载=挂载预设(子上下文,记录.配置.标识,记录.配置.插件列表)
        except Exception as 错误:
            记录.损坏=str(错误)
            自身._拥有.日志.警告(f'智能体预设 {记录.配置.标识}: {记录.损坏}')
            作用域对象.拆除()
            return
        世代值=世代(作用域对象,键,挂载)
        自身._世代表[键]=世代值
        记录.世代=世代值

        def 登记世代()->可调用:
            '世代随作用域登记，作用域拆除时从表里摘掉'
            自身._世代表[键]=世代值

            def 摘掉():
                自身._世代表.pop(键,None)

            return 摘掉

        子上下文.副作用(登记世代,'agent-preset.mount')

    def _诊断(自身,记录:定义)->str|None:
        """一条声明当前是否可用，不可用时给出原因。

        挂载失败是终态；已挂载的树每次读取都重审，因为等宿主服务的行会在宿主树
        结算后自己激活。所以读取方不得跑在宿主行自己的激活里
        """
        if 记录.世代 is None:
            return 记录.损坏
        树=记录.世代.挂载.加载器树
        审计=挂载审计工具.审计行列表(树)
        if len(审计.待定行)>0:
            自身.ctx.加载器.等待()
            审计=挂载审计工具.审计行列表(树)
        行列表=审计.失败行+审计.待定行
        if len(行列表)==0:
            return None
        return '\n'.join(行列表)

    def _收集(自身,世代值:世代):
        '已退役且无人持留才拆作用域'
        if not 世代值.已退役 or 世代值.用户数!=0:
            return
        自身._世代表.pop(世代值.作用域键,None)
        世代值.作用域.拆除()

    def 列出(自身)->list:
        '全部声明，含激活失败的。次序缺席视为正无穷，再按标识'
        行列表=[]
        for 记录 in 自身._定义表.values():
            声明=记录.配置
            行列表.append(智能体预设信息(
                声明.标识,
                '' if 声明.名称 is None else 声明.名称,
                '' if 声明.说明 is None else 声明.说明,
                声明.次序,
                自身._诊断(记录),
            ))
        行列表.sort(key=预设排序键)
        return 行列表

    def 远程列出(自身)->预设名册:
        '名册，每行标出是不是新会话默认'
        默认=自身.默认标识
        预设列表=[]
        for 预设项 in 自身.列出():
            预设列表.append(预设名册行(
                预设项.标识,
                预设项.标识==默认,
                None if 预设项.名称=='' else 预设项.名称,
                None if 预设项.说明=='' else 预设项.说明,
                预设项.次序,
                预设项.损坏说明,
            ))
        return 预设名册(tuple(预设列表))

    def 解析(自身,标识:str|None=None)->智能体预设信息:
        '不启动智能体，只读当前元数据'
        目标=自身.默认标识 if 标识 is None else 标识
        记录=自身._定义表[目标] if 目标 in 自身._定义表 else None
        if 记录 is None:
            raise 未知预设(目标,list(自身._定义表.keys()))
        return 智能体预设信息(目标,损坏说明=自身._诊断(记录))

    def 读取文档(自身,智能体预设:str)->预设文档:
        '把子插件列表按加载器自己的 YAML 方言写成文本，只供查看'
        记录=自身._定义表[智能体预设] if 智能体预设 in 自身._定义表 else None
        if 记录 is None:
            raise 未知预设(智能体预设,list(自身._定义表.keys()))
        声明=记录.配置
        return 预设文档(
            声明.标识,
            写出yaml配置(声明.插件列表,定时器延迟上限毫秒),
            声明.名称,
            声明.说明,
        )

    def 检查组合(自身,上下文:上下文|None=None)->tuple:
        '仍持留的修订，或某个智能体加入的那一版：活动模块与泄漏到根域的服务'
        if 上下文 is None:
            世代列表=list(自身._世代表.values())
        else:
            加入=自身._加入世代(上下文)
            世代列表=[] if 加入 is None else [加入]
        结果=[]
        for 世代值 in 世代列表:
            挂载=世代值.挂载
            结果.append(组合检查(
                挂载.预设标识,
                活动模块清单(挂载.加载器树),
                tuple(纤程归属工具.已泄漏服务列表(自身._拥有,挂载.纤程)),
            ))
        return tuple(结果)

    def 组合体库存清单(自身)->tuple:
        '不创建智能体，直接读各声明的插件行'
        默认=自身.默认标识
        结果=[]
        for 记录 in 自身._定义表.values():
            声明=记录.配置
            损坏=自身._诊断(记录)
            行=()
            if 记录.世代 is not None:
                行=挂载行清单(记录.世代.挂载.加载器树)
            elif 插件行校验工具.查找插件行问题(声明.插件列表) is None:
                行=声明行清单(声明.插件列表)
            结果.append(预设组合(
                声明.标识,声明.标识==默认,行,声明.名称,声明.说明,损坏,
            ))
        return tuple(结果)

    def _持留(自身,标识:str|None=None)->世代:
        '给当前可用修订加一份用户计数'
        目标=自身.默认标识 if 标识 is None else 标识
        while True:
            记录=自身._定义表[目标] if 目标 in 自身._定义表 else None
            if 记录 is None:
                raise 未知预设(目标,list(自身._定义表.keys()))
            损坏=自身._诊断(记录)
            if 目标 not in 自身._定义表 or 自身._定义表[目标] is not 记录:
                continue#诊断期间声明被换掉了，重试
            if 损坏 is not None or 记录.世代 is None:
                原因='' if 损坏 is None else 损坏
                raise 预设无效错误(
                    原因,
                    {'agentPreset':目标,'reason':原因},
                )
            记录.世代.用户数+=1
            return 记录.世代

    def _加入世代(自身,上下文:上下文)->世代|None:
        '某作用域键按父链接认到的常驻修订'
        键=上下文作用域标签.读取(上下文)
        if 键 is None:
            return None
        父键=作用域父链.获取作用域父(键)
        if 父键 is None:
            return None
        return 自身._世代表[父键] if 父键 in 自身._世代表 else None

    def _绑定(自身,上下文:上下文,世代值:世代):
        '把智能体作用域接到该修订'
        键=上下文作用域标签.读取(上下文)
        if 键 is None:
            raise 预设注册表错误('智能体预设绑定需要带作用域的上下文')
        绑定值=自身._绑定表[键] if 键 in 自身._绑定表 else None
        if 绑定值 is not None and 绑定值.世代 is 世代值:
            return
        if 绑定值 is None:
            自身._接入(上下文,键,世代值)
            return
        绑定值.父绑定句柄.改接(世代值.作用域键)
        旧=绑定值.世代
        世代值.用户数+=1
        绑定值.世代=世代值
        旧.用户数-=1
        自身._收集(旧)

    def _接入(自身,上下文:上下文,键:object,世代值:世代):
        '第一次把作用域接到修订'
        绑定值=作用域绑定(作用域父绑定.绑定(键,世代值.作用域键),世代值)
        世代值.用户数+=1
        自身._绑定表[键]=绑定值

        def 拆除效果()->可调用:
            '作用域拆除时放掉引用'
            def 清理():
                自身._绑定表.pop(键,None)
                绑定值.世代.用户数-=1
                自身._收集(绑定值.世代)
            return 清理

        上下文.副作用(拆除效果,'agent-preset.binding')

    def 挂载(自身,上下文:上下文,标识:str|None=None)->智能体预设信息:
        '把未发布的智能体接到当前修订'
        世代值=自身._持留(标识)
        try:
            自身._绑定(上下文,世代值)
            return 智能体预设信息(世代值.挂载.预设标识)
        finally:
            世代值.用户数-=1
            自身._收集(世代值)

    def 从父组合(自身,上下文:上下文,父上下文:上下文)->str|None:
        '子智能体加入父智能体所用的那份修订'
        加入=自身._加入世代(父上下文)
        if 加入 is None:
            return None
        键=上下文作用域标签.读取(上下文)
        if 键 is None:
            raise 预设注册表错误('子预设绑定需要作用域')
        if 键 in 自身._绑定表:
            raise 预设注册表错误('子智能体已经加入过预设')
        自身._接入(上下文,键,加入)
        return 加入.挂载.预设标识

    def 已组合预设(自身,上下文:上下文)->str|None:
        '活智能体正在使用的预设标识'
        加入=自身._加入世代(上下文)
        if 加入 is None:
            return None
        return 加入.挂载.预设标识

    def 取预设服务(自身,智能体:object,名称:str)->object|None:
        '读智能体所在预设隔离域里的服务'
        加入=自身._加入世代(智能体.ctx)
        if 加入 is None:
            return None
        return 按纤程取服务(自身._拥有,加入.挂载.纤程,名称)

    def 取得作用域(自身,标识:str|None=None)->作用域租约:
        '冷记录展示用的修订租约，读完调 拆除 放掉'
        世代值=自身._持留(标识)
        已拆除=False

        def 拆除():
            '放掉租约'
            nonlocal 已拆除
            if 已拆除:
                return
            已拆除=True
            世代值.用户数-=1
            自身._收集(世代值)

        return 作用域租约(世代值.作用域键,拆除)

    def 重组(自身,上下文:上下文,标识:str)->智能体预设信息:
        '空白智能体改接到另一预设'
        预设=自身.挂载(上下文,标识)
        try:
            自身._拥有.广播('tools/change')
        except Exception as 错误:
            自身._拥有.日志.警告(f'预设工具观察者: {错误}')
        return 预设

    def 选择(自身,智能体:object,智能体预设:str)->str:
        '首回合前选定预设并写进会话日志'
        with 自身._选择锁:
            边界=自身._拥有.sessionProjections.状态(智能体.session,'turnBoundary')
            if 边界 is not None and (边界['openTurnStartSeq'] is not None or 边界['lastTurn']>0):
                raise 预设已锁定错误(
                    '此会话已经开始',
                    {'sessionId':智能体.id,'agentPreset':智能体预设},
                )
            预设=自身.重组(智能体.ctx,智能体预设)
            智能体.session.追加('agent-preset/selected',{'agentPreset':预设.标识})
            return 预设.标识

default=智能体预设插件
