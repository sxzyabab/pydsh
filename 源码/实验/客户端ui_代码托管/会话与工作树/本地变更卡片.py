'分支范围有文件、且没有以当前分支为头的打开变更请求时，显示在列表上方'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,li,section,span,ul
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..差异视图.文件标签 import 文件标签
lazy from ..差异视图.变更地址 import 生成变更地址
lazy from ..样式_变更页 import 所有样式,样式模块

__all__=['本地变更卡片']


class 本地文件项(li):
    '展开后的一条文件。点它定位到这个文件'
    def __init__(自身,子节点:tuple|list,按下:可调用):
        '子节点是文件标签'
        super().__init__({},button({
            'data-dsh-css':样式模块,'class':'localFile','type':'button',
            '被点击时':按下,
        },*子节点))


class 本地变更卡片(组件):
    '基准、行数和文件数。点开变更视图，展开后可以定位到某个文件'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额与展开状态'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.展开=False

    def 取文件表(自身)->list|None:
        '没有本地变更时 None'
        本地=自身.属性.get('local')
        if not isinstance(本地,dict):
            return None
        文件表=本地.get('files')
        if not isinstance(文件表,list) or len(文件表)==0:
            return None
        return 文件表

    def 点击_切换按钮(自身,事件:object|None=None):
        '展开或收起文件'
        自身.展开=not 自身.展开
        自身.刷新()

    def 打开(自身,路径:str|None=None):
        '打开本地变更视图，可以定位到文件'
        回调=自身.属性.get('openChanges')
        if callable(回调):
            回调(生成变更地址({
                'sessionId':自身.属性.get('sessionId'),
                'source':{'kind':'local'},
            }),路径)

    def 点击_查看按钮(自身,事件:object|None=None):
        '不定位到单个文件'
        自身.打开(None)

    def 点击_创建按钮(自身,事件:object|None=None):
        '从当前分支创建变更请求'
        回调=自身.属性.get('createChangeRequest')
        if callable(回调):
            回调()

    def 子组件(自身)->tuple:
        '每个文件一个标签，路径变了标签自己改'
        文件表=自身.取文件表()
        if 文件表 is None:
            return ()
        项=[]
        for 文件 in 文件表:
            项.append(('标签:'+文件['path'],文件标签,{
                'path':文件['path'],
                'previousPath':文件.get('previousPath'),
            }))
        return tuple(项)

    def 渲染(自身)->object:
        '卡片头、统计行，展开时再加文件列表'
        #没有文件时整张卡片藏起
        文件表=自身.取文件表()
        表={'data-dsh-css':样式模块,'class':'local'}
        if 文件表 is None:
            表['hidden']=''
            return section(表)

        #统计新增和删除，仓库可写时才给创建按钮
        本地=自身.属性['local']
        新增=sum(文件项.get('additions') or 0 for 文件项 in 文件表)
        删除=sum(文件项.get('deletions') or 0 for 文件项 in 文件表)
        查看文=str(len(文件表))+' 个文件'+' +'+str(新增)+' -'+str(删除)
        查看标='查看本会话的变更：'+str(len(文件表))+' 个文件，新增 '+str(新增)+' 行，删除 '+str(删除)+' 行'
        切换=button({
            'data-dsh-css':样式模块,'class':'localToggle','type':'button',
            'aria-expanded':'true' if 自身.展开 else 'false',
            '被点击时':自身.点击_切换按钮,
        },'本地变更')
        引用=span({'data-dsh-css':样式模块,'class':'localRefs'},'HEAD → '+(本地.get('base') or ''))
        卡片头=div({'data-dsh-css':样式模块,'class':'localHead'},切换,引用)
        统计子=[button({
            'data-dsh-css':样式模块,'class':'localView','type':'button',
            'aria-label':查看标,
            '被点击时':自身.点击_查看按钮,
        },查看文)]
        if 自身.属性.get('repository') is not None and callable(自身.属性.get('createChangeRequest')):
            统计子.append(按钮('创建变更请求',变体='ghost',尺寸='sm',按下=自身.点击_创建按钮))
        统计行=div({'data-dsh-css':样式模块,'class':'localRow'},*统计子)
        子=[卡片头,统计行]

        #展开后按路径挂文件标签，点它定位
        if 自身.展开:
            文件项=[]
            for 文件 in 文件表:
                路径=文件['path']

                def 点击_文件(事件:object|None=None,钉路径:str=路径):
                    '定位到这个文件'
                    自身.打开(钉路径)

                坑=自身.取坑('标签:'+路径)
                钮子=() if 坑 is None else (坑,)
                文件项.append(本地文件项(钮子,点击_文件))
            子.append(ul({'data-dsh-css':样式模块,'class':'localFiles'},*文件项))
        return section(表,*子)
