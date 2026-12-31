'把一条对话目标滚进视野并闪一下高亮框。对话节点本身不动'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge import new as 新建对象
lazy from pywebbridge.元素 import div
lazy from .....工具.线程调度 import 线程调度器
lazy from ...样式_检查器 import 样式模块
lazy from .高亮 import 聊天高亮工具
lazy from .文档对象 import 聊天文档工具

__all__=['聊天定位器']

安静毫秒=150#滚动停这么久算安静。不发 scrollend 的浏览器也靠它放手
闪动毫秒=700#与样式里 chatRevealFlash 的动画时长是同一份
揭开重画毫秒=200#揭开收起的过程要等写入落地重画，取一小段
滚动键=frozenset({
    'ArrowUp','ArrowDown','PageUp','PageDown','Home','End',' ','Escape',
})#这些键可能只是读者在接着翻页，不打断平滑滚动


class 动画偏好工具:
    '读者是否要求减少动效'
    @staticmethod
    def 减弱动画(窗口:object)->bool:
        '读者要求减少动效。闪框与平滑滚动都不做'
        return 窗口.matchMedia('(prefers-reduced-motion: reduce)').matches is True


class 聊天定位器:
    '''一次延迟定位和页面上的闪框，同一时刻只保留一次

    目标按优先顺序找：已经显示的直接闪，在视野外的先滚，等滚动安静后再闪；
    藏着的过程先让它自己打开，等重画落地再量。整段编排都在自己身上，
    对话的渲染与请求通道一概不碰。'''

    def __init__(自身,获取对话根:可调用,锚表:object):
        '''获取对话根 交回当前会话的主对话列，这一页没有时是 None。
        锚表 是这一页的聊天行锚表：节点、分组与回合的身份在行记录上，DOM 只留空标记'''
        自身.获取对话根=获取对话根
        自身.锚表=锚表
        自身.等待帧=None#排好的下一拍，取消器
        自身.闪框=None#页面上的闪框
        自身.已闪=None#闪框的回收定时器，取消器
        自身.取消滚动=None#平滑滚动还在观察时的取消器

    def 定位(自身,目标列表:list):
        '把第一条能用的目标滚进视野再闪一下'
        自身.释放()
        目标清单=list(目标列表)

        def 第一拍():
            '等这一轮同步段结束再动页面。请求动画帧在本地就是这一拍'
            自身.等待帧=None
            对话列=自身.获取对话根()
            if 对话列 == None:
                return
            自身.搜索(对话列,目标清单,True)

        自身.等待帧=线程调度器.排微任务(第一拍)

    def 释放(自身):
        '撤掉这一轮留下的拍、滚动观察、闪框与定时器'
        取消等待=自身.等待帧
        if 取消等待 != None:
            自身.等待帧=None
            取消等待()
        取消滚动=自身.取消滚动
        if 取消滚动 != None:
            自身.取消滚动=None
            取消滚动()
        取消回收=自身.已闪
        if 取消回收 != None:
            自身.已闪=None
            取消回收()
        闪框=自身.闪框
        if 闪框 != None:
            自身.闪框=None
            闪框.remove()

    def 搜索(自身,对话列:object,目标清单:list,允许揭开:bool):
        '按优先顺序挑目标。要揭开收起的过程时，停在重画之后再量一次'
        for 初始 in 聊天文档工具.查找聊天目标(对话列,目标清单,自身.锚表):
            if not 对话列.contains(初始):
                continue
            藏着的=自身.藏着的祖先(初始,对话列)
            if len(藏着的)>0:
                if not 允许揭开:
                    continue
                自身.揭开(藏着的)
                #上游在这里用 flushSync 逼 React 当场重画，于是接着量的是同一批节点。
                #本地没有这一步：揭开是一次写入，重画要等下一轮落地，旧句柄也会被整棵换掉，
                #所以只能隔一拍按同一批目标重新找
                本次=目标清单

                def 重来():
                    '重画落地之后再找一次。这一轮不再揭开，藏着的候选就跳过'
                    自身.等待帧=None
                    当前=自身.获取对话根()
                    if 当前 == None:
                        return
                    自身.搜索(当前,本次,False)

                自身.等待帧=线程调度器.排期(揭开重画毫秒,重来)
                return
            窗口=初始.ownerDocument.defaultView
            if not 聊天文档工具.已显示(初始):
                continue
            盒子=初始.getBoundingClientRect()
            if 盒子.width<=0 or 盒子.height<=0:
                continue
            if 自身.获取对话根() is not 对话列:
                return
            if 聊天高亮工具.可见聊天矩形(初始) == None:
                if not 动画偏好工具.减弱动画(窗口):
                    自身.平滑滚动(初始,对话列,目标清单)
                    return
                初始.scrollIntoView({'behavior':'instant','block':'center','inline':'nearest'})
            自身.排队闪(初始,对话列,目标清单)
            return

        #一条能用的候选都没有时闪整个对话列，让读者至少看见定位落在这一页
        if 聊天文档工具.已显示(对话列) and 聊天高亮工具.可见聊天矩形(对话列) != None:
            自身.排队闪(对话列,对话列,目标清单)

    def 藏着的祖先(自身,元素:object,对话列:object)->list:
        '从目标往上，还没打开的 until-found 层。对话列本身不算'
        藏着的=[]
        当前=元素
        while 当前 != None and 当前 is not 对话列:
            if 当前.getAttribute('hidden')=='until-found':
                藏着的.append(当前)
            当前=当前.parentElement
        return 藏着的

    def 揭开(自身,藏着的:list):
        '''发 匹配前时 让收起的层自己打开，由外向内

        过程节点的打开只认它自己身上那个 匹配前时，所以事件要发到节点本身。
        上游还在滚动口上补发一次，本地滚动口没有对应监听，这里不补。'''
        for 元素 in reversed(藏着的):
            窗口=元素.ownerDocument.defaultView
            元素.dispatchEvent(新建对象(窗口.Event,'beforematch'))

    def 排队闪(自身,行元素:object,对话列:object,目标清单:list):
        '定位落地那一拍再闪。这一行不行就换候选，最后换整个对话列'

        def 闪一拍():
            '这一拍里决定闪在哪一块上'
            自身.等待帧=None
            if 自身.获取对话根() is not 对话列:
                自身.释放()
                return
            if 自身.闪(行元素):
                return
            for 候选 in 聊天文档工具.查找聊天目标(对话列,目标清单,自身.锚表):
                if 候选 is not 行元素 and 自身.闪(候选):
                    return
            if 行元素 is not 对话列 and 自身.闪(对话列):
                return
            自身.释放()

        自身.等待帧=线程调度器.排微任务(闪一拍)

    def 闪(自身,行元素:object)->bool:
        '在行上放一个会自己淡出的框，交回是否已经闪到'
        窗口=行元素.ownerDocument.defaultView
        if 动画偏好工具.减弱动画(窗口):
            自身.释放()
            return True
        if not 聊天文档工具.已显示(行元素):
            return False
        文档=行元素.ownerDocument
        #桥没有 animate()：淡出写在 chatRevealFlash 这条 CSS 动画里，回收交给下面的定时器，
        #两者共用同一个 闪动毫秒
        闪框=文档.创建元素(div({
            'class':'chatReveal chatRevealFlash',
            'data-dsh-css':样式模块,
            'data-session-inspector-highlight':'reveal',
            'aria-hidden':'true',
        }))
        if not 聊天高亮工具.放置聊天高亮(闪框,行元素):
            return False
        自身.闪框=文档.body.追加子节点(闪框)

        def 回收():
            '淡出结束，把框摘掉'
            自身.已闪=None
            if 自身.闪框 is 闪框:
                自身.释放()

        自身.已闪=线程调度器.排期(闪动毫秒,回收)
        return True

    def 平滑滚动(自身,目标元素:object,对话列:object,目标清单:list):
        '滚到目标，等滚动安静了再闪。读者一接手就停住并放弃这一轮'
        文档=目标元素.ownerDocument
        窗口=文档.defaultView
        祖先=set()
        元素=目标元素.parentElement
        while 元素 != None:
            祖先.add(元素)
            元素=元素.parentElement
        移动中=set()
        还在=[True]#这一轮观察是否继续
        安静=[None]#安静判定的定时器，取消器
        落定拍=[None]#scrollend 之后再等的那一拍，取消器

        def 目标自(事件:object)->object:
            '这次滚动落在目标所在的哪一个滚动口上'
            目标=事件.target
            if 目标 is 文档:
                目标=文档.scrollingElement
            if 目标 != None and 目标 in 祖先:
                return 目标
            return None

        def 清理():
            '摘掉这一轮挂到窗口上的全部监听与定时器'
            还在[0]=False
            if 安静[0] != None:
                安静[0]()
                安静[0]=None
            if 落定拍[0] != None:
                落定拍[0]()
                落定拍[0]=None
            窗口.removeEventListener('scroll',滚动时,True)
            窗口.removeEventListener('scrollend',结束时,True)
            for 名 in ('wheel','touchstart','pointerdown','keydown'):
                窗口.removeEventListener(名,打断,True)
            自身.取消滚动=None

        def 收尾():
            '滚动安静之后去闪'
            if not 还在[0]:
                return
            清理()
            自身.排队闪(目标元素,对话列,目标清单)

        def 等安静():
            '每次滚动都重置安静计时。一次性滚动与不发 scrollend 的浏览器都靠它收场'
            if 安静[0] != None:
                安静[0]()
            安静[0]=线程调度器.排期(安静毫秒,收尾)

        def 滚动时(事件:object):
            '只认目标所在的那几个滚动口'
            目标=目标自(事件)
            if 目标 == None:
                return
            移动中.add(目标)
            等安静()

        def 落定():
            '再等一拍，确认没有新的滚动'
            落定拍[0]=None
            if len(移动中)==0:
                收尾()

        def 结束时(事件:object):
            '这一个口停稳了，全部停稳才收场'
            目标=目标自(事件)
            if 目标 == None or 目标 not in 移动中:
                return
            移动中.discard(目标)
            if len(移动中)>0 or 落定拍[0] != None:
                return
            落定拍[0]=线程调度器.排微任务(落定)

        def 取消():
            '就地停住平滑滚动，不再等它滚完'
            if not 还在[0]:
                return
            清理()
            for 滚动口 in 祖先:
                if not 滚动口.isConnected:
                    continue
                可竖滚=滚动口.scrollHeight>滚动口.clientHeight
                可横滚=滚动口.scrollWidth>滚动口.clientWidth
                if 可竖滚 or 可横滚:
                    滚动口.scrollTo({
                        'top':滚动口.scrollTop,
                        'left':滚动口.scrollLeft,
                        'behavior':'instant',
                    })

        def 打断(事件:object):
            '读者接手就停。只有按键带 key，其余这几种事件一律算接手'
            键=事件.key
            if isinstance(键,str) and 键 not in 滚动键:
                return
            取消()
            自身.释放()

        自身.取消滚动=取消
        窗口.addEventListener('scroll',滚动时,True)
        窗口.addEventListener('scrollend',结束时,True)
        for 名 in ('wheel','touchstart','pointerdown','keydown'):
            窗口.addEventListener(名,打断,True)
        等安静()
        目标元素.scrollIntoView({'behavior':'smooth','block':'center','inline':'nearest'})
