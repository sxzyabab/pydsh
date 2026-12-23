'im_ 系列工具与其提示词段落：im_read、im_history、im_members、im_send、im_reply、im_send_file、im_read_image 与 im_read_file'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...内核.工具 import 工具定义工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .协议 import 即时通讯配置
from .工具模式 import (
    错误模式,消息模式,读结果模式,历史结果模式,成员结果模式,发送结果模式,读图结果模式,读文件结果模式,
)
from .工具共用 import 紧凑json,限制文本,返回真
from .工具执行 import (
    执行读取之,执行历史之,执行成员之,执行读图之,执行读文件之,执行发送之,执行回复之,
)
from .工具指引 import 提供指引

__all__=['登记工具','工具名单','工具段落名','工具段落顺序','工具宿主']

工具段落名='tool:im'
工具段落顺序=80

工具名单=('im_read','im_history','im_members','im_send','im_reply','im_send_file','im_read_image','im_read_file')

聊天参数={'type':'string','description':'聊天键（机器人|聊天标识）或裸聊天标识；省略就用你的主场聊天。'}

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
    上下文.systemPrompt.段落({
        'name':工具段落名,
        'order':工具段落顺序,
        'interpolate':False,
        'text':提供指引(宿主,配置),
    })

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
    上下文.tools.登记(工具定义工具.定义工具({
        'name':'im_read',
        'description':'读一条你可以读的即时通讯消息：发送者、时间、正文、引用与媒体标识。',
        'parameters':{
            'message':{'type':'string','required':True,
                'description':'消息键（机器人|标识）或消息列表里显示的每聊天序号 #12。'},
            'chat':聊天参数,
        },
        'output':{'schema':{'oneOf':[读结果模式,错误模式]},'render':渲染},
        'isConcurrencySafe':返回真,
        'execute':执行读取之(宿主),
    }))

    上下文.tools.登记(工具定义工具.定义工具({
        'name':'im_history',
        'description':'读一个你能读的即时通讯聊天的一页消息。before 往旧翻，after 往新翻，两个游标都是聊天内序号。',
        'parameters':{
            'chat':聊天参数,
            'before':{'type':'integer','description':'只要序号比这个游标更小的消息。'},
            'after':{'type':'integer','description':'只要序号比这个游标更大的消息。'},
            'limit':{'type':'integer','description':'每页条数，受运营方配置的历史上限约束。'},
        },
        'output':{'schema':{'oneOf':[历史结果模式,错误模式]},'render':渲染},
        'isConcurrencySafe':返回真,
        'execute':执行历史之(宿主,配置),
    }))

    上下文.tools.登记(工具定义工具.定义工具({
        'name':'im_members',
        'description':'列出一个你能读的聊天里的成员，每人带上能点到他的那段 markdown：提及寻址平台用户 id 并显示名字。'
            '用 query 筛选，不要手动翻页。',
        'parameters':{
            'chat':聊天参数,
            'query':{'type':'string','description':'只保留名字里带着这段文字的成员；比手动翻大聊天更省事。'},
        },
        'output':{'schema':{'oneOf':[成员结果模式,错误模式]},'render':渲染},
        'isConcurrencySafe':返回真,
        'execute':执行成员之(宿主,配置),
    }))

    上下文.tools.登记(工具定义工具.定义工具({
        'name':'im_read_image',
        'description':'读一条媒体标签（如 [图片 #12.1]）指向的图片并看到它。',
        'parameters':{
            'chat':聊天参数,
            'id':{'type':'string','required':True,'description':'像 12.1 这样的稳定媒体标识，来自 [图片 #12.1]。'},
        },
        'output':{'schema':{'oneOf':[读图结果模式,错误模式]},'render':渲染图片},
        'isConcurrencySafe':返回真,
        'execute':执行读图之(宿主),
    }))

    if 配置.工具.只读:
        return

    #可写：readOnly 关掉之后才登记发送和回复
    上下文.tools.登记(工具定义工具.定义工具({
        'name':'im_send',
        'description':'往一个你能写的即时通讯聊天发一条 markdown 消息。返回投递状态：confirmed、failed、'
            'uncertain 或 partial。',
        'parameters':{
            'chat':聊天参数,
            'text':{'type':'string','required':True,'description':'要作为一条消息发出的完整 markdown。'},
            'thread':{'type':'string',
                'description':'要发进去的线程标识；省略就在这次会话最后回答的线程里作答，没有线程就在聊天本身。'},
        },
        'output':{'schema':{'oneOf':[发送结果模式,错误模式]},'render':渲染},
        'execute':执行发送之(宿主),
    }))

    上下文.tools.登记(工具定义工具.定义工具({
        'name':'im_reply',
        'description':'往一个你能写的即时通讯聊天回复一条消息；回复线程或话题里的消息就留在那个线程里。',
        'parameters':{
            'chat':聊天参数,
            'message':{'type':'string','required':True,'description':'要回答的消息，按键（机器人|标识）或每聊天序号。'},
            'text':{'type':'string','required':True,'description':'完整的 markdown 回复正文。'},
            'thread':{'type':'boolean','description':'同时回答在那条消息所在的线程里。'},
        },
        'output':{'schema':{'oneOf':[发送结果模式,错误模式]},'render':渲染},
        'execute':执行回复之(宿主),
    }))

    #文件：文件系统那一层就绪后才登记读文件
    def 登记文件工具(作用域:上下文):
        '文件工具需要文件系统那一层，只有那一层存在时才登记'
        作用域.tools.登记(工具定义工具.定义工具({
            'name':'im_read_file',
            'description':'把一条媒体标签（如 [文件 #12.2 report.pdf]）指向的文件保存进你的工作区，'
                '并交回用文件工具打开的路径。',
            'parameters':{
                'chat':聊天参数,
                'id':{'type':'string','required':True,
                    'description':'像 12.2 这样的稳定媒体标识，来自 [文件 #12.2 report.pdf]。'},
            },
            'output':{'schema':{'oneOf':[读文件结果模式,错误模式]},'render':渲染},
            'isConcurrencySafe':返回真,
            'execute':执行读文件之(宿主),
        }))
    上下文.依赖启动(['tools','fs','workingDirectory'],登记文件工具)
