'按会话登记链接工作树所属仓库的 Git 目录，授权跟着会话目录走且从不落盘。移到新目录时，旧授权在提交移动的同一步结束，早于对新目录的读取'
from __future__ import annotations
import sys
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...文件系统.文件系统 import 文件系统错误
from ...沙盒.沙盒策略 import 政策解析请求
from .异常 import 沙盒策略git错误
from .链接工作树 import 获取已存在目录,查找链接工作树,是否词法上位于根下
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

__all__=['授权','沙盒策略git插件']

@数据类
class 授权:
    '一个会话已登记的 Git 目录、读取它时会话所在的目录，以及撤销它的拆除器'
    读取目录:str
    已登记目录:str
    拆除:object

class 沙盒策略git插件:
    '活会话的授权跟着干活目录走。Windows 忽略额外可写目录，不登记'
    依赖=['fs','sandboxPolicy','workingDirectory']

    def __init__(自身,上下文:上下文):
        '记下上下文，并建好每个会话一份的授权表与警告去重表。本包没有配置'
        自身.上下文=上下文
        自身.授权表={}
        自身.已警告目录={}
        自身.停止中=False

    def 初始化(自身):
        'Windows 之外才登记；寿命与监听都挂在本插件纤程上'
        if sys.platform=='win32':
            return
        自身.断言政策服务可登记()
        自身.登记寿命()
        自身.登记监听()

    def 断言政策服务可登记(自身):
        '''按会话登记是本包唯一的落点。

        上游的落点是沙箱政策的 registerWritableRoot；本仓库的沙盒策略服务目前没有这个方法，
        因此在加载期就报出来，不留到第一次会话移动时变成一条属性错误
        '''
        if not hasattr(自身.上下文.sandboxPolicy,'登记会话可写根'):
            raise 沙盒策略git错误(
                '沙盒策略_git：沙盒政策服务缺按会话登记可写目录的接口（登记会话可写根，'
                '对应上游的 registerWritableRoot），工作树共享的 Git 目录无法授权给会话',
            )

    def 登记寿命(自身):
        '卸载时停掉后续读取，并撤掉本插件登记的每一份授权'
        def 拆除():
            自身.停止中=True
            for 会话 in list(自身.授权表):
                自身.释放(会话)
            自身.已警告目录.clear()
        自身.上下文.副作用(拆除,'sandboxPolicyGit.grants')

    def 登记监听(自身):
        '会话创建、目录提交与拆除事件驱动读取和清理'
        上下文=自身.上下文

        def 智能体已创建(派发对象:object,载荷:dict):
            '会话接受输入之前先读一遍它目录的布局'
            智能体=载荷['agent']
            自身.读取(智能体,上下文.workingDirectory.取当前目录(智能体.session))

        def 会话目录已变(派发对象:object,会话:会话,事件:会话事件):
            '提交移动的同一步换授权，不会有政策把新目录与旧目录的 Git 目录拼在一起'
            if 事件.类型!='working-directory/change':
                return
            智能体=上下文.agents.获取(会话.id)
            if 智能体 is None:
                return
            自身.读取(智能体,事件.数据['cwd'])

        def 智能体已拆除(派发对象:object,载荷:dict):
            '会话离开登记表，它的授权一并结束'
            自身.释放(载荷['agent'].session)

        def 会话已拆除(派发对象:object,会话:会话):
            '会话离开存储，授权与警告去重一并清掉'
            自身.释放(会话)
            自身.已警告目录.pop(会话,None)

        上下文.监听('agent/created',智能体已创建)
        上下文.监听('session/event',会话目录已变,{'前置':True})
        上下文.监听('agent/disposed',智能体已拆除)
        上下文.监听('session/disposed',会话已拆除)

    def 释放(自身,会话:会话):
        '结束该会话当前那条登记'
        登记=自身.授权表.pop(会话,None)
        if 登记 is not None:
            登记.拆除()

    def 能否伪造(自身,会话:会话,找到:object)->bool:
        '''会话能否借别人的授权写入指明共享目录的指针文件。

        这种文件对会话还没拿到的目录不构成证明。布局本身已排除会话工作区根里的管理目录，
        这里只再挡掉部署方或其他插件已经授予的管理目录
        '''
        登记=自身.授权表.get(会话)
        if 登记 is not None and 登记.已登记目录==找到.共享目录:
            return False
        政策=自身.上下文.sandboxPolicy.解析(政策解析请求(会话))
        已授予表=政策.附加可写根
        if 已授予表 is None:
            return False
        for 已授予 in 已授予表:
            实在目录=获取已存在目录(自身.上下文.fs,已授予,已授予)
            if 实在目录 is not None and 是否词法上位于根下(实在目录,找到.管理目录):
                return True
        return False

    def 读取(自身,智能体:object,会话目录:str):
        '读取该目录的 Git 布局，并用结果整份替换这个会话的授权'
        if 自身.停止中:
            return
        会话=智能体.session
        登记=自身.授权表.get(会话)
        if 登记 is not None and 登记.读取目录!=会话目录:
            自身.释放(会话)
        try:
            找到=查找链接工作树(自身.上下文.fs,会话目录)
            if 找到 is None or 自身.能否伪造(会话,找到):
                目录=None
            else:
                目录=找到.共享目录
        except (文件系统错误,OSError) as 错误:
            自身.记一次警告(会话,会话目录,错误)
            目录=None
        #读取期间会话换了目录或已拆除，这一次结果作废；那次移动有自己的读取
        if 自身.上下文.agents.获取(智能体.id) is not 智能体:
            return
        if 自身.上下文.workingDirectory.取当前目录(会话)!=会话目录:
            return
        登记=自身.授权表.get(会话)
        if 登记 is not None and 登记.已登记目录==目录:
            return
        自身.释放(会话)
        if 目录 is None:
            return
        拆除=自身.上下文.sandboxPolicy.登记会话可写根(会话,目录)
        自身.授权表[会话]=授权(会话目录,目录,拆除)

    def 记一次警告(自身,会话:会话,会话目录:str,错误:object):
        '同一会话在同一个目录上只报一次；下一次读取仍会重试。文案不带路径'
        if 自身.已警告目录.get(会话)==会话目录:
            return
        自身.已警告目录[会话]=会话目录
        自身.上下文.日志.警告(
            f'沙盒策略_git：读不出会话目录的 Git 布局，它的 Git 目录暂不可写（{type(错误).__name__}）',
        )
