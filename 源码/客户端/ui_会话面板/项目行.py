'环境分区里的工作目录行'
from __future__ import annotations
import re
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import div,span,text
from ...工具.工作区路径 import 缩写家目录路径,路径展示拆分
from ..ui_基础界面组件 import 组件
from .图标 import 图标关文件夹
from .样式_项目行 import 样式模块,所有样式

__all__=['项目行','项目行规格','读项目行规格','样式模块','所有样式']

根路径模式=re.compile(r'^(?:[/\\]|[A-Za-z]:[/\\])$')
行尾分隔符=re.compile(r'[/\\]+$')
会话列表变了='session/list-changed'#会话列表适配层广播
工作区列表变了='workspaces/changed'#工作区注册表广播


@数据类(frozen=True)
class 项目行规格:
    '''工作目录行这一轮要画的东西。
    目标交给右键菜单，是目录种类加会话与绝对路径。
    '''
    会话标识:object
    路径:object
    展示:str
    目录名:str
    父目录:str
    目标:object


def 取创建目录(快照:dict,会话标识:object)->object|None:
    '会话摘要里记录下来的创建目录。摘要缺席或没有 cwd 就当作没有'
    表=快照['byId']
    if 会话标识 not in 表:
        return None
    摘要=表[会话标识]
    if 'cwd' not in 摘要 or 摘要['cwd'] == None:
        return None
    return 摘要['cwd']


def 取工作区路径(快照:object,会话标识:object)->object|None:
    '列着这一会话的工作区路径。按宿主列出的顺序取第一个；没有 path 的项跳过'
    for 项 in 快照.条目:
        if 会话标识 not in 项.会话标识:
            continue
        if 项.路径 is None:
            continue
        return 项.路径
    return None


def 取家目录(事实:dict)->object|None:
    '宿主事实里的家目录。缺席就是没有，路径不做家目录缩写'
    if 'home' not in 事实 or 事实['home'] == None:
        return None
    return 事实['home']


def 读项目行规格(属性:dict)->项目行规格|None:
    '''外部服务只在这里读一次，缺省语义如下。
    会话面 的列表里没有本会话或摘要没有 cwd 时创建目录当作没有。
    工作区 列表里没有列本会话的工作区时工作区路径当作没有。
    宿主信息 里没有 home 时家目录当作没有。
    三条路径都没有时返回 None，调用方不画行。
    '''
    if 'sessionId' not in 属性:
        raise ValueError('工作目录行缺少 sessionId')
    会话标识=属性['sessionId']
    创建于=取创建目录(属性['会话面'].list.取快照(),会话标识)
    工作区路径=取工作区路径(属性['工作区'].读列表(),会话标识)
    家=取家目录(属性['宿主信息'])
    路径=创建于
    if 路径 == None:
        路径=工作区路径
    if 路径 == None:
        return None
    展示=缩写家目录路径(路径,家)
    拆=路径展示拆分(展示)
    名=拆['name']
    目录=拆['directory']
    父=目录 if 根路径模式.match(目录) else 行尾分隔符.sub('',目录)
    目标={'kind':'directory','value':{'sessionId':会话标识,'path':路径}}
    return 项目行规格(
        会话标识=会话标识,路径=路径,展示=展示,目录名=名,父目录=父,目标=目标)


class 项目行(组件):
    '工作目录行，右键菜单与行尾菜单开目录菜单'
    __样式表__=所有样式
    必需份额=('会话面','工作区','宿主信息')
    __监听事件__=(会话列表变了,工作区列表变了)#会话列表或工作区列表变了就换自己

    def 渲染(自身)->object:
        '路径未知时只交空壳；否则名字、父路径与图标'
        规格=读项目行规格(自身.属性)
        if 规格 == None:
            return div({'style':'display:contents'})
        文件夹子=[span({'class':'name','data-dsh-css':样式模块},
            text(规格.目录名))]
        if 规格.父目录!='':
            文件夹子.append(span({'class':'parent','data-dsh-css':样式模块},
                text(规格.父目录)))
        文件夹=span({
            'class':'folder',
            'data-dsh-css':样式模块,
            'tabIndex':0,
            'title':'工作目录'+'\n'+规格.展示,
        },*文件夹子)
        体=span({'data-row-part':'body'},
            span({'data-row-part':'icon','aria-hidden':'true'},
                图标关文件夹({})),
            span({'data-row-part':'content'},文件夹),
        )
        菜单=span({'data-row-part':'menu'})
        return div({'data-session-panel-row':'','data-session-panel-project':''},
            体,菜单)
