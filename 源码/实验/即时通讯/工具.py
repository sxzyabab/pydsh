'im_ 系列工具与其提示词段落：im_read、im_history、im_members、im_send、im_reply、im_send_file、im_read_image 与 im_read_file'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查,Annotated
from ...内核.工具 import 线上键
from .工具共用 import 紧凑json,限制文本
from .工具执行 import (
    执行读取,执行历史,执行成员,执行读图,执行读文件,执行发送,执行回复,
)
from .工具指引 import 提供指引
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .协议 import 即时通讯配置

__all__=['登记工具','工具名单','工具段落名','工具段落顺序','工具宿主']

工具段落名='tool:im'
工具段落顺序=80

工具名单=('im_read','im_history','im_members','im_send','im_reply','im_send_file','im_read_image','im_read_file')

聊天说明='聊天键（机器人|聊天标识）或裸聊天标识；省略就用你的主场聊天。'


class 工具宿主:
    '工具需要的那一份宿主面。全部是本包内的对象，属性名用中文'

    def __init__(自身,发送:object,读取消息:object,成员:object,机器人:object,会话宿主:object,历史:object,输出:object,媒体:object):
        '逐项记下，不做转发包装'
        自身.发送=发送
        自身.读取消息=读取消息
        自身.成员=成员
        自身.机器人=机器人
        自身.会话宿主=会话宿主
        自身.历史=历史
        自身.输出=输出
        自身.媒体=媒体


def 登记工具(上下文:上下文,宿主:工具宿主,配置:即时通讯配置):
    '在有 tools 与 systemPrompt 的上下文上登记全部工具和提示词段落'
    #提示词：上下文有 systemPrompt 时先挂这一段
    上下文.systemPrompt.段落(
        工具段落名,
        工具段落顺序,
        提供指引(宿主,配置),
        插值=False,
    )

    def 渲染(_参数:object,结果值:dict)->list:
        '把结果值渲染成一段有界文本'
        return [{'type':'text','text':限制文本(紧凑json(结果值),配置)}]

    def 渲染图片(_参数:object,结果值:dict)->list:
        '读图结果：一张图成为图片块，拒绝或跳过仍是文本'
        if 结果值.get('status')=='error' or 结果值.get('image') is None:
            return 渲染(_参数,结果值)
        附件=结果值['image']['attachment']
        return [
            {'type':'text','text':限制文本(紧凑json({'id':结果值['id'],'chat':结果值['chat']}),配置)},
            {'type':'image','attachment':附件},
        ]

    #只读：消息、历史、成员和图片，不看 readOnly
    @上下文.tools.登记(
        描述='读一条你可以读的即时通讯消息：发送者、时间、正文、引用与媒体标识。',
        渲染=渲染,
        可并行=lambda: True,
    )
    def 读消息(
        消息键:Annotated[str,线上键('message'),'消息键（机器人|标识）或消息列表里显示的每聊天序号 #12。'],
        聊天:Annotated[str|None,线上键('chat'),聊天说明]=None,
        *,
        执行,
    )->dict:
        '读一条消息'
        return 执行读取(宿主,消息键,聊天,执行)

    @上下文.tools.登记(
        描述='读一个你能读的即时通讯聊天的一页消息。before 往旧翻，after 往新翻，两个游标都是聊天内序号。',
        渲染=渲染,
        可并行=lambda: True,
    )
    def 读历史(
        聊天:Annotated[str|None,线上键('chat'),聊天说明]=None,
        之前:Annotated[int|None,线上键('before'),'只要序号比这个游标更小的消息。']=None,
        之后:Annotated[int|None,线上键('after'),'只要序号比这个游标更大的消息。']=None,
        条数:Annotated[int|None,线上键('limit'),'每页条数，受运营方配置的历史上限约束。']=None,
        *,
        执行,
    )->dict:
        '读一页消息'
        return 执行历史(宿主,配置,聊天,之前,之后,条数,执行)

    @上下文.tools.登记(
        描述='列出一个你能读的聊天里的成员，每人带上能点到他的那段 markdown：提及寻址平台用户 id 并显示名字。用 query 筛选，不要手动翻页。',
        渲染=渲染,
        可并行=lambda: True,
    )
    def 列成员(
        聊天:Annotated[str|None,线上键('chat'),聊天说明]=None,
        查询:Annotated[str|None,线上键('query'),'只保留名字里带着这段文字的成员；比手动翻大聊天更省事。']=None,
        *,
        执行,
    )->dict:
        '翻页列出成员'
        return 执行成员(宿主,配置,聊天,查询,执行)

    @上下文.tools.登记(
        描述='读一条媒体标签（如 [图片 #12.1]）指向的图片并看到它。',
        渲染=渲染图片,
        可并行=lambda: True,
    )
    def 读图片(
        媒体标识:Annotated[str,线上键('id'),'像 12.1 这样的稳定媒体标识，来自 [图片 #12.1]。'],
        聊天:Annotated[str|None,线上键('chat'),聊天说明]=None,
        *,
        执行,
    )->dict:
        '按媒体标识读图'
        return 执行读图(宿主,聊天,媒体标识,执行)

    if 配置.工具.只读:
        return

    #可写：readOnly 关掉之后才登记发送和回复
    @上下文.tools.登记(
        描述='往一个你能写的即时通讯聊天发一条 markdown 消息。返回投递状态：confirmed、failed、uncertain 或 partial。',
        渲染=渲染,
    )
    def 发送(
        文本:Annotated[str,线上键('text'),'要作为一条消息发出的完整 markdown。'],
        聊天:Annotated[str|None,线上键('chat'),聊天说明]=None,
        线程:Annotated[str|None,线上键('thread'),'要发进去的线程标识；省略就在这次会话最后回答的线程里作答，没有线程就在聊天本身。']=None,
        *,
        执行,
    )->dict:
        '发一条 markdown 消息'
        return 执行发送(宿主,聊天,文本,线程,执行)

    @上下文.tools.登记(
        描述='往一个你能写的即时通讯聊天回复一条消息；回复线程或话题里的消息就留在那个线程里。',
        渲染=渲染,
    )
    def 回复(
        消息键:Annotated[str,线上键('message'),'要回答的消息，按键（机器人|标识）或每聊天序号。'],
        文本:Annotated[str,线上键('text'),'完整的 markdown 回复正文。'],
        聊天:Annotated[str|None,线上键('chat'),聊天说明]=None,
        线程:Annotated[bool|None,线上键('thread'),'同时回答在那条消息所在的线程里。']=None,
        *,
        执行,
    )->dict:
        '引用一条消息作答'
        return 执行回复(宿主,聊天,消息键,文本,线程,执行)

    #文件：文件系统那一层就绪后才登记读文件
    def 登记文件工具(作用域:上下文):
        '文件工具需要文件系统那一层，只有那一层存在时才登记'

        @作用域.tools.登记(
            描述='把一条媒体标签（如 [文件 #12.2 report.pdf]）指向的文件保存进你的工作区，并交回用文件工具打开的路径。',
            渲染=渲染,
            可并行=lambda: True,
        )
        def 读文件(
            媒体标识:Annotated[str,线上键('id'),'像 12.2 这样的稳定媒体标识，来自 [文件 #12.2 report.pdf]。'],
            聊天:Annotated[str|None,线上键('chat'),聊天说明]=None,
            *,
            执行,
        )->dict:
            '按媒体标识取文件'
            return 执行读文件(宿主,聊天,媒体标识,执行)

        return 读文件

    上下文.依赖启动(['tools','fs','workingDirectory'],登记文件工具)
