'快捷键速查的界面描述：对话框根、内容、命令行与页脚'
from __future__ import annotations
lazy from pywebbridge.元素 import (
    button,div,footer,h2,h3,header,input,li,p,section,span,ul,
)
lazy from ..ui_基础界面组件 import 名次匹配
lazy from ..ui_基础界面组件 import 描边图标集
lazy from .图标 import 快捷键图标
lazy from .样式_参考 import 样式模块
lazy from .快捷键规格 import 矢量图形,键帽,搜索路径,刷新路径,组名
lazy from .快捷键规格 import 读目录列,读配置表,排序列
lazy from .快捷键规格 import 读快捷键速查规格,速查外壳,快捷键速查规格

__all__=['速查渲染']

速查面板变了='shortcuts/panel-changed'#速查存储换值后广播
快捷键状态变了='shortcuts/changed'#快捷键注册表重算完广播


class 速查渲染:
    '快捷键速查的界面描述。只读这一轮的数据，不持有状态'

    def 读份额(自身)->tuple:
        '这一轮的四个快照与派生计数'
        规格=读快捷键速查规格(自身.属性)
        状态=规格.存储.读快照()
        目录=读目录列(规格.快捷键.读目录())
        固定=读目录列(规格.快捷键.读固定目录())
        配置=规格.快捷键.读配置()
        配置状态,配置修订,档案=读配置表(配置)
        键名=str(规格.运行时)+':'+str(规格.平台)
        档案项=档案.get(键名)
        已改=0 if 档案项 is None else len(档案项)
        return 规格,状态,目录,固定,配置状态,配置修订,已改

    def 正打开(自身)->bool:
        '开合只看存储快照'
        规格=读快捷键速查规格(自身.属性)
        状态=规格.存储.读快照()
        return 状态.打开 is True

    def 计算根(自身,内容:object,追加块:list,吐司坑:object)->object:
        '整页遮罩根。关着时隐藏，空根不会挡住页面'
        属性={'class':'root','data-dsh-css':样式模块}
        if 自身.正打开() is not True:
            属性['hidden']=True
            return div(属性)
        块=list(速查外壳.拼对话框(自身.点击_关闭按钮,内容))
        块.extend(追加块)
        if 吐司坑 is not None:
            块.append(吐司坑)
        return div(属性,*块)

    def 计算内容(自身,规格:快捷键速查规格,状态:object,目录:list,固定:list,配置状态:object,已改:int,忙:bool,目标标识:object,编辑坑:object)->object:
        '标题、搜索、列表与页脚'
        头子=[h2({'class':'title','data-dsh-css':样式模块},'快捷键'),
            button({
                'class':'close',
                'data-dsh-css':样式模块,
                'type':'button',
                'aria-label':'关闭快捷键',
                '被点击时':自身.点击_关闭按钮,
            },描边图标集.关闭描边({'size':14}))]
        if 忙:
            头子[1]['disabled']=True
        查询=自身.搜索词(状态)
        搜索场=div({
            'class':'searchField',
            'data-dsh-css':样式模块,
            'role':'search',
            'aria-label':'搜索快捷键',
        },矢量图形(搜索路径,'searchIcon',14,14,'0 0 14 14',False),input({
            'class':'search',
            'data-dsh-css':样式模块,
            'type':'search',
            'aria-label':'搜索快捷键',
            'placeholder':'搜索快捷键',
            'value':查询,
            '输入中时':自身.输入查询,
        }))
        列表=div({'class':'list','data-dsh-css':样式模块},
            *自身.计算列表(目录,固定,配置状态,已改,查询,目标标识,编辑坑))
        #配置就绪且已有改动时才允许恢复全部默认
        可恢复=忙 is not True and 配置状态=='ready' and 已改>0
        恢复=button({
            'class':'resetAll',
            'data-dsh-css':样式模块,
            'type':'button',
            '被点击时':自身.点击_恢复全部按钮,
        },矢量图形(刷新路径,None,12,12,'0 0 16 16',True),'恢复全部默认')
        if not 可恢复:
            恢复['disabled']=True
        if 已改>0:
            计数文=str(已改)+' 项已自定义'
        else:
            计数文=''
        计数=span({
            'class':'modifiedCount',
            'data-dsh-css':样式模块,
        },计数文)
        if 已改==0:
            计数['hidden']=True
        页脚=footer({'class':'footer','data-dsh-css':样式模块},
            恢复,计数)
        return div({
            'class':'contents',
            'data-dsh-css':样式模块,
        },
            header({'class':'header','data-dsh-css':样式模块},*头子),
            div({'class':'searchRow','data-dsh-css':样式模块},搜索场),
            列表,
            页脚,
        )

    def 计算列表(自身,目录:list,固定:list,配置状态:object,已改:int,查询:str,目标标识:object,编辑坑:object)->list:
        '按组和搜索结果画命令行。正在编辑的那一行放编辑器的坑'
        条目=[]
        for 行 in 目录:
            键面=[]
            for 键 in 行['keys']:
                if 键!='+':
                    键面.append(键)
            if 行['aria'] is None:
                无障碍=''
            else:
                无障碍=行['aria']
            名字=list(行['aliases'])
            名字.append('+'.join(键面))
            名字.append(''.join(键面))
            名字.append(无障碍)
            #搜索名再带一份把 Meta 写成 Cmd 的读法
            名字.append(无障碍.replace('Meta','Cmd'))
            拷贝=dict(行)
            拷贝['names']=名字
            拷贝['group']='application'
            条目.append(拷贝)
        for 行 in 固定:
            拷贝=dict(行)
            拷贝['names']=[行['id'],' '.join(行['keys'])]
            条目.append(拷贝)
        条目=排序列(条目)
        扁平=[]
        for 行 in 条目:
            for 名 in 行['names']:
                扁平.append({'name':名,'label':行['label'],'row':行})
        排序=名次匹配.按名排序(扁平,查询)
        匹配=[]
        见过=set()
        for 项 in 排序:
            行=项['row']
            if 行['id'] in 见过:
                continue
            见过.add(行['id'])
            匹配.append(行)
        区列表=[]
        for 组 in ('application','input','menus','approval'):
            行组=[]
            for 行 in 匹配:
                if 行['group']==组:
                    行组.append(行)
            if len(行组)==0:
                continue
            行们=[]
            for 行 in 行组:
                行们.append(自身.计算行(行,配置状态,目标标识,编辑坑))
            块=[]
            if 组!='application':
                块.append(h3({
                    'data-dsh-css':样式模块,
                    'class':'group',
                },组名[组]))
            块.append(ul({'data-dsh-css':样式模块,'class':'rows'},*行们))
            区列表.append(section({
                'data-dsh-css':样式模块,
                'aria-label':组名[组],
            },*块))
        if len(匹配)==0:
            区列表.append(p({
                'data-dsh-css':样式模块,
                'class':'hint',
                'role':'status',
            },'没有匹配的快捷键'))
        return 区列表

    def 计算行(自身,行条目:dict,配置状态:object,目标标识:object,编辑坑:object)->object:
        '一条命令行。可改的行带编辑按钮，正在编辑的行留一个格子'
        正在编=目标标识 is not None and 目标标识==行条目['id']
        项子=[]
        if 行条目['modified'] and not 正在编:
            钮属性={
                'type':'button',
                'class':'rowButton',
                'data-dsh-css':样式模块,
                'aria-label':'修改'+行条目['label']+'快捷键',
                '被点击时':自身.点击_行(行条目['id']),
            }
            #配置没就绪或整表在忙时，修改钮不可按
            if 自身.忙 or 配置状态!='ready':
                钮属性['disabled']=True
            项子.append(button(钮属性))
        项子.append(span({
            'data-dsh-css':样式模块,
            'class':'commandLabel',
        },行条目['label']))
        if 行条目['modified']:
            if 正在编:
                格子=[]
                if 编辑坑 is not None:
                    格子.append(编辑坑)
                项子.append(span({
                    'data-dsh-css':样式模块,
                    'class':'binding',
                },*格子))
            else:
                绑定子=[span({
                    'data-dsh-css':样式模块,
                    'class':'rowActions',
                },快捷键图标('edit'))]
                if len(行条目['keys'])==0:
                    绑定子.append(span({
                        'data-dsh-css':样式模块,
                        'class':'unbound',
                    },'暂无快捷键'))
                else:
                    绑定子.append(键帽(行条目['keys'],'keyBadge'))
                项子.append(span({
                    'data-dsh-css':样式模块,
                    'class':'binding',
                },*绑定子))
        else:
            项子.append(span({
                'data-dsh-css':样式模块,
                'class':'binding',
            },键帽(行条目['keys'],'fixedKeyBadge')))
        return li({'data-dsh-css':样式模块,'class':'row'},*项子)

    def 搜索词(自身,状态:object)->str:
        '这一轮的查询。快照缺席时是空串'
        if 状态 is None:
            return ''
        return str(状态.查询)
