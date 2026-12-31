'''一台 MCP 服务器的表单：远程的 URL 与认证，或本地命令、参数、环境变量。

草稿留在实例上，宿主值只在打开时读一次；保存成功后由数据层广播，页签自己收起表单。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import replace as 替换

lazy from pywebbridge.元素 import button,div,h3,input,li,option,select,span,text,textarea,ul

lazy from ...客户端.ui_基础界面组件 import 组件,基础界面错误
lazy from .控制 import 连接器变了
lazy from .表单 import 问题表,表单工具,服务器草稿
lazy from .样式_连接器 import 样式模块,所有样式
if 仅类型检查:
    from .表单 import 服务器草稿

__all__=['服务器表单']


class 表单页工具:
    '表单页上一颗字段的描述'

    @staticmethod
    def 字段(标题:str,控件:object)->object:
        '一颗字段：标题加控件'
        return div({'class':'字段','data-dsh-css':样式模块},
            span({'class':'字段名','data-dsh-css':样式模块},标题),控件)


class 服务器表单(组件):
    '服务器表单。草稿是本实例的状态，写回全交给数据层'
    __样式表__=所有样式
    必需份额=('控制器','名称','关闭')
    __监听事件__=(连接器变了,)#宿主值换代就重画

    def __init__(自身,属性:dict):
        '按份额里的服务器读出初始草稿。名称是空串就是新服务器'
        super().__init__(属性)
        名称=属性['名称']
        自身.原名=None if 名称=='' else 名称
        自身.问题=()
        if 自身.原名 is None:
            自身.草稿=服务器草稿()
            return
        自身.草稿=自身.从表读(自身.原名)

    def 从表读(自身,名称:str)->服务器草稿:
        '从当前服务器表读这一台的草稿'
        for 项 in 自身.属性['控制器'].读快照()['服务器']:
            if 项.名称==名称:
                配置=项.配置
                请求头=表单工具.映射(配置.get('headers'))
                令牌=''
                其余={}
                for 键,值 in 请求头.items():
                    if 键.lower()=='authorization' and 表单工具.文本(值).startswith('Bearer '):
                        令牌=表单工具.文本(值)[len('Bearer '):]
                        continue
                    其余[键]=值
                参数=[]
                if isinstance(配置.get('args'),list):
                    参数=[表单工具.文本(项值) for 项值 in 配置['args']]
                授权=表单工具.映射(配置.get('oauth'))
                if 令牌!='':
                    认证='token'
                elif 'oauth' in 配置:
                    认证='oauth'
                else:
                    认证='none'
                return 服务器草稿(
                    名称=名称,
                    传输='stdio' if 配置.get('transport')=='stdio' else 'streamable-http',
                    网址=表单工具.文本(配置.get('url')),
                    请求头=表单工具.键值文本(其余),
                    命令=表单工具.文本(配置.get('command')),
                    参数='\n'.join(参数),
                    环境=表单工具.键值文本(表单工具.映射(配置.get('env'))),
                    工作目录=表单工具.文本(配置.get('cwd')),
                    认证=认证,
                    令牌=令牌,
                    客户端标识=表单工具.文本(授权.get('clientId')),
                    范围=表单工具.文本(授权.get('scope')),
                )
        raise 基础界面错误('这台服务器已经不在服务器表里')

    def 渲染(自身)->object:
        '标题、字段、问题行与底栏'
        新=自身.原名 is None
        草稿=自身.草稿
        字段=[表单页工具.字段('名称',input({
            'type':'text','value':草稿.名称,'class':'输入','data-dsh-css':样式模块,
            '输入中时':自身.改文本('名称'),
            'disabled':not 新,
        }))]
        字段.append(表单页工具.字段('连接方式',select({
            'class':'输入','data-dsh-css':样式模块,
            '已变更时':自身.改选择('传输'),
        },
            option({'value':'streamable-http','selected':草稿.传输!='stdio'},'URL'),
            option({'value':'stdio','selected':草稿.传输=='stdio'},'本地命令'),
        )))
        if 草稿.传输=='stdio':
            字段.append(表单页工具.字段('启动命令',input({
                'type':'text','value':草稿.命令,'class':'输入','data-dsh-css':样式模块,
                '输入中时':自身.改文本('命令'),
            })))
            字段.append(表单页工具.字段('参数（一行一个）',自身.多行(草稿.参数,'参数')))
            字段.append(表单页工具.字段('环境变量（一行一项，写成 名称=值）',自身.多行(草稿.环境,'环境')))
            字段.append(表单页工具.字段('工作目录（可选）',input({
                'type':'text','value':草稿.工作目录,'class':'输入','data-dsh-css':样式模块,
                '输入中时':自身.改文本('工作目录'),
            })))
        else:
            字段.append(表单页工具.字段('URL',input({
                'type':'text','value':草稿.网址,'class':'输入','data-dsh-css':样式模块,
                'placeholder':'https://','输入中时':自身.改文本('网址'),
            })))
            字段.append(表单页工具.字段('认证',select({
                'class':'输入','data-dsh-css':样式模块,
                '已变更时':自身.改选择('认证'),
            },
                option({'value':'none','selected':草稿.认证=='none'},'无'),
                option({'value':'token','selected':草稿.认证=='token'},'Bearer 令牌'),
                option({'value':'oauth','selected':草稿.认证=='oauth'},'OAuth'),
            )))
            if 草稿.认证=='token':
                字段.append(表单页工具.字段('令牌',input({
                    'type':'password','value':草稿.令牌,'class':'输入','data-dsh-css':样式模块,
                    '输入中时':自身.改文本('令牌'),
                })))
            if 草稿.认证=='oauth':
                字段.append(表单页工具.字段('Client ID（可选）',input({
                    'type':'text','value':草稿.客户端标识,'class':'输入','data-dsh-css':样式模块,
                    '输入中时':自身.改文本('客户端标识'),
                })))
                字段.append(表单页工具.字段('Scope（可选）',input({
                    'type':'text','value':草稿.范围,'class':'输入','data-dsh-css':样式模块,
                    '输入中时':自身.改文本('范围'),
                })))
            字段.append(表单页工具.字段('请求头（一行一项，写成 名称=值）',自身.多行(草稿.请求头,'请求头')))
        子=[h3({'class':'标题','data-dsh-css':样式模块},'添加 MCP 服务器' if 新 else '编辑 '+草稿.名称),
            div({'class':'表单','data-dsh-css':样式模块},*字段)]
        if len(自身.问题)>0:
            子.append(ul({'class':'问题','data-dsh-css':样式模块,'role':'alert'},
                *[li({},问题表.get(码,码)) for 码 in 自身.问题]))
        底=[button({
            'type':'button','class':'动作','data-dsh-css':样式模块,
            '被点击时':自身.点关闭,
        },'取消')]
        if not 新:
            底.append(button({
                'type':'button','class':'动作','data-dsh-css':样式模块,
                '被点击时':自身.点删除,
            },'删除'))
        底.append(button({
            'type':'button','class':'动作','data-dsh-css':样式模块,
            '被点击时':自身.点保存,
        },'保存'))
        子.append(div({'class':'底栏','data-dsh-css':样式模块},*底))
        return div({'class':'节','data-dsh-css':样式模块,'data-服务器表单':''},*子)

    def 多行(自身,值:str,键:str)->object:
        '多行输入。文本走子节点，三行起步'
        return textarea({
            'class':'输入 多行','data-dsh-css':样式模块,'rows':'3',
            '输入中时':自身.改文本(键),
        },text(值))

    def 改文本(自身,键:str)->可调用:
        '一颗输入框的输入回调'
        def 输入中(事件:object):
            '把这一轮的文本并进草稿'
            自身.草稿=替换(自身.草稿,**{键:事件.target.value})
            自身.问题=()
            自身.刷新()
        return 输入中

    def 改选择(自身,键:str)->可调用:
        '一颗下拉的变更回调'
        def 已变更(事件:object):
            '换这一项并重画'
            自身.草稿=替换(自身.草稿,**{键:事件.target.value})
            自身.问题=()
            自身.刷新()
        return 已变更

    def 点关闭(自身,_事件:object=None):
        '丢掉草稿回列表'
        自身.属性['关闭']()

    def 点保存(自身,_事件:object=None):
        '校验后交给数据层写。写入失败时数据层已把原因广播出来'
        控制=自身.属性['控制器']
        他人=[项.名称 for 项 in 控制.读快照()['服务器'] if 项.名称!=自身.原名]
        原配置=None
        if 自身.原名 is not None:
            原配置=控制.服务器表().get(自身.原名)
        问题=表单工具.校验草稿(自身.草稿,他人,原配置)
        if len(问题)>0:
            自身.问题=tuple(问题)
            自身.刷新()
            return
        if 控制.保存(自身.草稿,自身.原名) is True:
            自身.属性['关闭']()

    def 点删除(自身,_事件:object=None):
        '删掉这一台并回列表'
        if 自身.属性['控制器'].删除(自身.原名) is True:
            自身.属性['关闭']()
