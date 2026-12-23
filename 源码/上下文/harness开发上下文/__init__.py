'告诉模型当前 harness 检出位置和网页界面地址。值只走运行时上下文；既往段落是已发布会话里嵌过路径或网址的单行提示，有则沿用'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import json#检出路径与网址按 JSON 字符串写入上下文
import os#从本文件上溯到检出根
from dataclasses import dataclass as 数据类
from ...会话.会话投影 import 投影定义
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话事件

包名='@deepseek-ai/dsh-harness-dev-context'
检出根=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))#源码包上溯到中文仓库根
检出上下文名='harness:source'
网页表面上下文名='app:web-surface'
既往提示投影键='harnessDevLegacyPrompt'
检出指导=('检出位置与当前工作目录是两个值，可能不同；'
    '绝不要从检出路径推断工作目录。用 pwd 确定当前工作目录。'
    '仅用此检出检查或扩展 DSH 本身。')
检出提示='运行时上下文给出的是 DeepSeek Harness 实现的检出位置。'+检出指导#不含路径的提示段
网页指导=('当用户说「这个页面」「这个图形界面」或「这个应用」（也包括 "this page"、"this GUI"、"this app"）而未指出别的目标时，指的就是这个图形界面。'
    '浏览器不提供隐式的 DOM、路由或截图上下文。'
    '客户端插件的 HMR 接收器是活动的，但只有同一检出里也在运行 `pnpm run dev:web` 来重建插件包时，客户端插件的改动才会不刷新页面就重新加载；在承诺自动更新之前先确认那个监视器。'
    '其他任何改动——apps/web 外壳和普通包——都需要重建受影响的 Web 产物，并在刷新页面后核对此现有 URL。'
    '另起一个服务器不会更新这个图形界面。'
    'apps/web 的 Vite 入口会构建外壳，但它不是独立应用，因为只有 dsh web 会注入 window.__DSH_BOOT__。'
    '除非用户要求，不要启动替代服务器；如果需要，请使用受管理的后台任务，并核对其确切 URL。')
网页提示='你正在通过运行时上下文所给出 URL 的 DeepSeek Harness Web 图形界面与用户交互。'+网页指导#不含网址的提示段
@数据类(frozen=True)
class 既往前后文:
    '已发布会话里嵌过路径或网址的固定前后文'
    前文:str
    后文:str

@数据类(frozen=True)
class 既往段落状态:
    '投影记下的检出段与网页段。检查点出入仍用原键'
    检出:str|None
    网页:str|None

    def 转字典(自身)->dict:
        '写成会话投影检查点字典'
        return {'source':自身.检出,'web':自身.网页}

既往检出=既往前后文(
    'The DeepSeek Harness implementation checkout is at ',
    '. The checkout location and current working directory are separate values and may differ; '
        'never infer the working directory from this path. Use pwd to determine the current working directory. '
        'Use this checkout only to inspect or extend DSH itself.',
)#已发布会话里嵌过路径的固定前后文
既往网页=既往前后文(
    'You are interacting with the user through the DeepSeek Harness Web GUI at ',
    '. When the user refers to "this page", "this GUI", or "this app" without naming another target, they mean this GUI. '
        'The browser provides no implicit DOM, route, or screenshot context. '
        'The client-plugin HMR receiver is active, but client-plugin changes reload without a refresh only while '
        '`pnpm run dev:web` is also running from this same checkout to rebuild their bundles; verify that watcher before promising automatic updates. '
        'Every other change — the apps/web shell and plain packages — requires rebuilding the affected Web artifacts and verifying this existing URL after a page refresh. '
        'Starting another server does not update this GUI. '
        'The apps/web Vite entry builds the shell but is not a standalone application because only dsh web injects window.__DSH_BOOT__. '
        'Do not start a replacement server unless the user asks; if one is needed, use a managed background job and verify its exact URL.',
)#已发布会话里嵌过网址的固定前后文
一无所有=既往段落状态(None,None)

def 截取既往段落(提示:str,前后文:既往前后文)->str|None:
    '前后文之间的一整行，没有或跨行则空'
    起点=提示.find(前后文.前文)
    if 起点<0:
        return None
    终点=提示.find(前后文.后文,起点+len(前后文.前文))
    if 终点<0:
        return None
    段落=提示[起点:终点+len(前后文.后文)]
    if '\n' in 段落:
        return None
    return 段落

def 重放既往提示(状态:dict,事件:会话事件)->dict:
    '只把单块非空系统文本记进已接纳段落，其它事件保持原状态'
    当前=既往段落状态(状态['source'],状态['web'])
    if 事件.类型!='system/message':
        return 当前.转字典()
    内容=事件.数据['message']['content']
    if len(内容)!=1:
        return 当前.转字典()
    内容块=内容[0]
    if 内容块['type']!='text' or 内容块['text']=='':
        return 当前.转字典()
    检出=截取既往段落(内容块['text'],既往检出)
    网页=截取既往段落(内容块['text'],既往网页)
    if 检出==当前.检出 and 网页==当前.网页:
        return 当前.转字典()
    return 既往段落状态(检出,网页).转字典()

def 创建初始既往()->dict:
    '投影初值：检出段和网页段都还没有'
    return 一无所有.转字典()

class harness开发上下文插件:
    '登记两段说明、对应运行时上下文，以及会话已接纳段落的投影'
    依赖=['systemPrompt','sessionProjections','webApp']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        def 读取已接纳段落(组装:dict)->既往段落状态:
            '本会话已接纳的带值段落；没有会话则两边都空'
            智能体=组装['agent'] if 'agent' in 组装 else None
            会话=None if 智能体 is None else 智能体.session
            if 会话 is None:
                return 一无所有
            原始=上下文.sessionProjections.状态(会话,既往提示投影键)
            return 既往段落状态(原始['source'],原始['web'])
        def 选取检出段文本(组装:dict)->str:
            '已接纳的检出段优先，否则用不含路径的说明'
            段落=读取已接纳段落(组装).检出
            return 检出提示 if 段落 is None else 段落
        def 选取网页段文本(组装:dict)->str:
            '已接纳的网页段优先，否则用不含网址的说明'
            段落=读取已接纳段落(组装).网页
            return 网页提示 if 段落 is None else 段落
        def 生成网页地址文本()->str:
            '当前网页界面地址'
            return '当前 DeepSeek Harness Web 图形界面 URL：'+json.dumps(上下文.webApp.getAdvertisedUrl())+'。'
        #已接纳的带值段落优先，否则登记不含路径或网址的说明
        上下文.sessionProjections.登记(投影定义(
            既往提示投影键,1,None,创建初始既往,重放既往提示,
        ))
        上下文.systemPrompt.段落({
            'name':检出上下文名,
            'order':上下文.systemPrompt.获取段落顺序('HARNESS_SOURCE'),
            'interpolate':False,
            'text':选取检出段文本,
        })
        上下文.systemPrompt.上下文({
            'name':检出上下文名,
            'order':上下文.systemPrompt.获取上下文顺序('HARNESS_SOURCE'),
            'interpolate':False,
            'text':'当前 DeepSeek Harness 实现检出：'+json.dumps(检出根)+'。',
        })
        上下文.systemPrompt.段落({
            'name':网页表面上下文名,
            'order':上下文.systemPrompt.获取段落顺序('WEB_SURFACE'),
            'interpolate':False,
            'text':选取网页段文本,
        })
        上下文.systemPrompt.上下文({
            'name':网页表面上下文名,
            'order':上下文.systemPrompt.获取上下文顺序('WEB_SURFACE'),
            'interpolate':False,
            'text':生成网页地址文本,
        })

__all__=['包名','harness开发上下文插件']

default=harness开发上下文插件