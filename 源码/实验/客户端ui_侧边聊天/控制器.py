'侧边会话的界面控制：开一场侧边会话、打开它、改名、复制标识、归档与撤销，以及把侧边回复插回主对话'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...客户端.样式工具 import 剪贴板工具
lazy from ...工作区.工作区.异常 import 工作区活动会话错误
lazy from .异常 import 侧边聊天错误
lazy from .资源 import 生成侧边会话地址, 解析侧边会话地址
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .服务 import 侧边聊天服务

__all__=[
    '侧边通知','侧边重命名目标','侧边归档确认','侧边聊天控制器','通知变了',
]

通知变了='sidechat/notice-changed'#通知、改名目标或归档确认换了
保持默认毫秒=3000
撤销保持毫秒=6000


@数据类(frozen=True)
class 侧边通知:
    '一条结果提示。撤销会话标识与重开的来源只在归档类通知上出现'
    序号:int
    文本:str
    成功:bool=False
    保持毫秒:int=保持默认毫秒
    撤销会话:object=None
    重开於:tuple=()


@数据类(frozen=True)
class 侧边重命名目标:
    '待改名的侧边会话，初稿标题取行上已有那一份'
    会话标识:str
    标题:str


@数据类(frozen=True)
class 侧边归档确认:
    '运行中的侧边会话要先确认停掉，活动是宿主报回来的工作条目'
    会话标识:str
    显示标题:str
    活动:tuple


class 侧边聊天控制器:
    '一个页面上只有一份。界面的入口都经过这里，宿主服务只认分叉与归档两个口'
    def __init__(自身,上下文:上下文,服务:侧边聊天服务):
        '记下上下文与宿主服务，序号与关闭标记从这里起'
        自身.上下文=上下文
        自身.服务=服务
        自身.序号=0
        自身.关闭中=False
        自身.通知=None
        自身.重命名目标=None
        自身.归档确认=None

    def 读通知(自身)->侧边通知|None:
        '当前这条提示。没有就是 None'
        return 自身.通知

    def 读重命名目标(自身)->侧边重命名目标|None:
        '打开着的改名目标。没有就是 None'
        return 自身.重命名目标

    def 读归档确认(自身)->侧边归档确认|None:
        '打开着的归档确认。没有就是 None'
        return 自身.归档确认

    def 变了(自身):
        '一次写入广播一次，浮层据此重画'
        自身.上下文.广播(通知变了)

    def 发布(自身,文本:str,成功:bool=False,保持毫秒:int=保持默认毫秒,撤销会话:object=None,重开於:tuple=()):
        '换一条提示。序号往前走，同一句重复也重新弹出'
        自身.序号=自身.序号+1
        自身.通知=侧边通知(
            序号=自身.序号,文本=文本,成功=成功,
            保持毫秒=保持毫秒,撤销会话=撤销会话,重开於=tuple(重开於),
        )
        自身.变了()

    def 收起通知(自身):
        '关掉当前这条提示'
        if 自身.通知 is None:
            return
        自身.通知=None
        自身.变了()

    def 是侧边会话(自身,会话标识:str)->bool:
        '这场会话有没有写下过侧边标记'
        绑定=自身.上下文.sessions.binding(会话标识)
        if 绑定 is None:
            return False
        return 绑定.session.projections.面('sidechatSide').取快照() is not None

    def 创建(自身,会话标识:str,摆放:dict|None=None)->bool:
        '从这场会话分一场侧边会话，再在来源的右栏里打开它'
        if 自身.关闭中:
            return False
        if 自身.上下文.sidebarRight.读在屏() is None:
            自身.发布('侧边对话未创建：当前没有在屏幕上的对话')
            return False
        行=自身.上下文.sessions.list.取快照()['byId'].get(会话标识)
        if 行 is None:
            自身.发布('侧边对话未创建：找不到这场会话')
            return False
        if 行.get('origin')=='subagent':
            自身.发布('子智能体会话不能开侧边对话')
            return False
        if 自身.是侧边会话(会话标识):
            自身.发布('侧边对话不能再开侧边对话')
            return False
        try:
            结果=自身.服务.fork({'sessionId':会话标识,'titlePrefix':'侧边对话'})
        except 侧边聊天错误 as 错误:
            自身.报告创建失败(错误)
            return False
        子标识=结果['sessionId']
        选项={'kind':'sidechat'}
        if 摆放 is not None:
            选项.update(摆放)
        try:
            自身.上下文.sidebarRight.在会话打开资源(
                会话标识,生成侧边会话地址(子标识),选项)
        except Exception as 错误:
            自身.上下文.日志.错误('侧边聊天：打开侧边对话页签失败',错误)
            自身.发布('侧边对话已创建，但页签没能打开')
            return False
        return True

    def 报告创建失败(自身,错误:object):
        '把宿主的拒绝翻成一句中文提示'
        码=getattr(错误,'代码','')
        if 码=='session/fork-unavailable':
            自身.发布('来源对话还没有已开始的回合，无法从它分叉')
            return
        if 码=='session/not-found':
            自身.发布('侧边对话创建失败：来源对话已经不存在')
            return
        if 码=='gateway/bad-request':
            自身.发布('这场对话不能开侧边对话')
            return
        自身.发布('侧边对话创建失败：'+str(错误))
        自身.上下文.日志.错误('侧边聊天：分叉失败',错误)

    def 请求重命名(自身,会话标识:str,标题:str,显示标题:str):
        '打开改名对话框，初稿用持久标题，没有就退回行上的显示标题'
        初稿=标题 if 标题 else 显示标题
        自身.重命名目标=侧边重命名目标(会话标识=会话标识,标题=初稿)
        自身.变了()

    def 关闭重命名(自身):
        '收起改名对话框，不改会话'
        if 自身.重命名目标 is None:
            return
        自身.重命名目标=None
        自身.变了()

    def 重命名(自身,会话标识:str,标题:str):
        '经会话控制器改名。失败原样抛出，由对话框显示原因'
        自身.上下文.sessionController.重命名会话({'sessionId':会话标识,'title':标题})

    def 复制会话标识(自身,会话标识:str):
        '写进发起这一页的剪贴板，并说明成没成'
        if 剪贴板工具.写剪贴板(str(会话标识)) is True:
            自身.发布('会话标识已复制',成功=True)
            return
        自身.发布('复制失败，请检查剪贴板权限')

    def 归档(自身,会话标识:str):
        '静默归档并关掉页签。运行时被宿主拒绝就改成先确认'
        if 自身.关闭中:
            return
        重开於=自身.打开着的来源(会话标识)
        try:
            自身.上下文.uiWorkspace.archiveSession(会话标识)
        except 工作区活动会话错误 as 拒绝:
            行=自身.上下文.sessions.list.取快照()['byId'].get(会话标识)
            显示=会话标识 if 行 is None else 行['displayTitle']
            自身.归档确认=侧边归档确认(
                会话标识=会话标识,显示标题=显示,活动=tuple(拒绝.活动 or ()),
            )
            自身.变了()
            return
        except Exception as 错误:
            自身.上下文.日志.错误('侧边聊天：归档失败',错误)
            自身.发布('归档失败')
            return
        自身.关闭页签(会话标识)
        自身.发布('已归档',成功=True,保持毫秒=撤销保持毫秒,
            撤销会话=会话标识,重开於=重开於)

    def 关闭归档确认(自身):
        '收起归档确认，不归档'
        if 自身.归档确认 is None:
            return
        自身.归档确认=None
        自身.变了()

    def 停止并归档(自身,会话标识:str):
        '先停掉在跑的工作再归档，并给一次撤销'
        重开於=自身.打开着的来源(会话标识)
        try:
            自身.上下文.uiWorkspace.archiveSession(会话标识,{'stopActivity':True})
        except Exception as 错误:
            自身.上下文.日志.错误('侧边聊天：停止并归档失败',错误)
            自身.归档确认=None
            自身.发布('归档失败')
            return
        自身.归档确认=None
        自身.关闭页签(会话标识)
        自身.发布('已停止并归档',成功=True,保持毫秒=撤销保持毫秒,
            撤销会话=会话标识,重开於=重开於)

    def 撤销归档(自身,会话标识:str,重开於:list|tuple):
        '恢复会话，并把归档时关掉的页签在原来的来源里重开'
        if 自身.关闭中:
            return
        try:
            自身.上下文.uiWorkspace.unarchiveSession(会话标识)
        except Exception as 错误:
            自身.上下文.日志.错误('侧边聊天：撤销归档失败',错误)
            自身.发布('恢复失败')
            return
        for 来源 in 重开於:
            自身.上下文.sidebarRight.在会话打开资源(
                来源,生成侧边会话地址(会话标识),{'kind':'sidechat'})
        自身.发布('已恢复',成功=True)

    def 打开着的来源(自身,会话标识:str)->list:
        '右栏里还开着这场会话的来源对话。撤销归档按它重开页签'
        地址=生成侧边会话地址(会话标识)
        来源=[]
        for 行 in 自身.上下文.sidebarRight.标签清单.读():
            if 行['kind']!='sidechat' or 行['contentId']!=地址:
                continue
            if 行['sessionId'] not in 来源:
                来源.append(行['sessionId'])
        return 来源

    def 关闭页签(自身,会话标识:str):
        '关掉所有指向这场会话的侧栏页签'
        地址=生成侧边会话地址(会话标识)
        for 行 in list(自身.上下文.sidebarRight.标签清单.读()):
            if 行['kind']!='sidechat' or 行['contentId']!=地址:
                continue
            自身.上下文.sidebarRight.在会话关闭(行['sessionId'],行['tabId'])

    def 是最后一个页签(自身,子标识:str,关闭于:str,关闭签:object)->bool:
        '除了正要关的这张，本窗口还有没有指向同一场会话的页签'
        地址=生成侧边会话地址(子标识)
        for 行 in 自身.上下文.sidebarRight.标签清单.读():
            if 行['kind']!='sidechat' or 行['contentId']!=地址:
                continue
            if 行['sessionId']==关闭于 and 行['tabId']==关闭签:
                continue
            return False
        return True

    def 关闭已归档页签(自身):
        '工作区归档集变了就关掉对应的页签。别的窗口归档的也一并关'
        if 自身.关闭中:
            return
        归档=set(自身.上下文.workspaceRegistry.归档会话标识列)
        if len(归档)==0:
            return
        for 行 in list(自身.上下文.sidebarRight.标签清单.读()):
            if 行['kind']!='sidechat':
                continue
            子标识=解析侧边会话地址(行['contentId'])
            if 子标识 is None or 子标识 not in 归档:
                continue
            自身.上下文.sidebarRight.在会话关闭(行['sessionId'],行['tabId'])

    def 插入主对话(自身,子标识:str,文本:str)->bool:
        '把侧边对话的一段回复引用进来源会话的撰写器'
        净=文本.strip()
        if 自身.关闭中 or 净=='':
            return False
        列表=自身.上下文.sessions.list.取快照()
        行=列表['byId'].get(子标识)
        来源=None if 行 is None else 行.get('parentId')
        if 来源 is None or 来源 not in 列表['byId']:
            自身.发布('无法插入：找不到来源对话')
            return False
        if 来源 in 自身.上下文.workspaceRegistry.归档会话标识列:
            自身.发布('无法插入：来源对话已经归档')
            return False
        if 自身.上下文.sidebarRight.读在屏()!=来源:
            自身.上下文.uiWorkspace.openSession(来源)
        try:
            壳=自身.上下文.conversation.input.shell(来源)
        except Exception as 错误:
            自身.上下文.日志.警告('侧边聊天：来源对话的撰写器不可用',错误)
            自身.发布('无法插入：来源对话的撰写器不可用')
            return False
        if 壳.insertQuote(净) is not True:
            自身.发布('无法插入：撰写器现在不接受引用')
            return False
        return True

    def 拆除(自身):
        '停止接纳新的操作。已经发出的操作在宿主上照常结束'
        自身.关闭中=True
        自身.通知=None
        自身.重命名目标=None
        自身.归档确认=None
