'插件端点收成 none、read、write 三档'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,p,span
lazy from ....客户端.ui_基础界面组件 import 分段控件
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..分享选项 import 分享选项工具
lazy from .样式_分享对话框 import 样式模块,所有样式

__all__=['层级选择','选择键','相同键','读已存层级','分享能力选择']

分隔='\u0000'


def 层级选择(提供:list,层级:object)->list:
    'read 带上全部可读端点。write 再带上可写端点。空组不写入'
    结果=[]
    for 能力组 in 提供:
        可读=[] if 层级=='none' else list(能力组.get('readable') or [])
        可写=list(能力组.get('writable') or []) if 层级=='write' else []
        if len(可读)==0 and len(可写)==0:
            continue
        结果.append({'plugin':能力组['plugin'],'readable':可读,'writable':可写})
    return 结果


def 选择键(组列:list)->list:
    '插件名和读写种类都算进键里，再排序'
    键列=[]
    for 能力组 in 组列:
        插件=能力组.get('plugin')
        for 端点 in 能力组.get('readable') or []:
            键列.append(插件+分隔+'readable'+分隔+端点)
        for 端点 in 能力组.get('writable') or []:
            键列.append(插件+分隔+'writable'+分隔+端点)
    键列.sort()
    return 键列


def 相同键(左列:list,右列:list)->bool:
    '两列键完全一样'
    if len(左列)!=len(右列):
        return False
    序号=0
    for 一项 in 左列:
        if 一项!=右列[序号]:
            return False
        序号=序号+1
    return True


def 读已存层级(提供:list,已存:list)->dict:
    '对不上任何一档就标 stale，控件回到 none'
    键列=选择键(已存)
    if len(键列)==0:
        return {'tier':'none','stale':False}
    有可写=False
    for 能力组 in 提供:
        if len(能力组.get('writable') or [])>0:
            有可写=True
    if 有可写 and 相同键(键列,选择键(层级选择(提供,'write'))):
        return {'tier':'write','stale':False}
    if 相同键(键列,选择键(层级选择(提供,'read'))):
        return {'tier':'read','stale':False}
    return {'tier':'none','stale':True}


class 分享能力选择(组件):
    '端点档位、说明，以及这一档现在暴露什么'
    __样式表__=所有样式
    需要页面能力=True

    def 子组件(自身)->tuple:
        '有提供端点时才挂档位控件'
        #没有提供端点就不挂
        属性=自身.属性
        提供=属性.get('offered') or []
        if len(提供)==0:
            return ()

        #看这一组有没有可读、可写
        译函数=属性.get('t')
        层级=属性.get('tier') or 'none'
        有可读=False
        有可写=False
        for 能力组 in 提供:
            if len(能力组.get('readable') or [])>0:
                有可读=True
            if len(能力组.get('writable') or [])>0:
                有可写=True
        读项={'value':'read','label':分享选项工具.获取文案(译函数,'dialog.capabilities.tier.read')}
        if 有可读 is not True:
            读项['disabled']=True
            读项['title']=分享选项工具.获取文案(译函数,'dialog.capabilities.noReadable')
        写项={'value':'write','label':分享选项工具.获取文案(译函数,'dialog.capabilities.tier.write')}
        if 有可写 is not True:
            写项['disabled']=True
            写项['title']=分享选项工具.获取文案(译函数,'dialog.capabilities.noWritable')

        #none、read、write 三段
        return (('分段',分段控件,{
            'id':属性.get('controlId'),
            'label':分享选项工具.获取文案(译函数,'dialog.capabilities'),
            'value':层级,
            'disabled':属性.get('disabled') is True,
            'options':[
                {'value':'none','label':分享选项工具.获取文案(译函数,'dialog.capabilities.tier.none')},
                读项,写项,
            ],
            'onChange':属性.get('onPick'),
        }),)

    def 摘要(自身,译函数:可调用|object,层级:str,过期:bool,可读数:int,可写数:int)->str:
        '一行说明现在暴露了什么'
        if 过期:
            return 分享选项工具.获取文案(译函数,'dialog.capabilities.stale')
        if 层级=='read':
            return 分享选项工具.获取文案(译函数,'dialog.capabilities.summary.read',{'count':可读数})
        if 层级=='write':
            return 分享选项工具.获取文案(译函数,'dialog.capabilities.summary.write',{'readable':可读数,'writable':可写数})
        return 分享选项工具.获取文案(译函数,'dialog.capabilities.none')

    def 渲染(自身)->object:
        '说明、档位控件、三条限制与摘要'
        #没有提供端点就空着
        属性=自身.属性
        提供=属性.get('offered') or []
        if len(提供)==0:
            return div({'class':'capabilities','data-dsh-css':样式模块})

        #数可读和可写端点
        译函数=属性.get('t')
        层级=属性.get('tier') or 'none'
        过期=属性.get('stale') is True
        有可读=False
        有可写=False
        可读数=0
        可写数=0
        for 能力组 in 提供:
            可读数=可读数+len(能力组.get('readable') or [])
            可写数=可写数+len(能力组.get('writable') or [])
            if len(能力组.get('readable') or [])>0:
                有可读=True
            if len(能力组.get('writable') or [])>0:
                有可写=True

        #档位下面写限制和摘要
        子节点=[p({'class':'hint','data-dsh-css':样式模块},
            分享选项工具.获取文案(译函数,'dialog.capabilities.description'))]
        分段坑=自身.取坑('分段')
        if 分段坑 is not None:
            子节点.append(分段坑)
        if 有可写:
            子节点.append(span({'class':'testWarn','data-dsh-css':样式模块},
                分享选项工具.获取文案(译函数,'dialog.capabilities.writeHint')))
        if 有可读 is not True:
            子节点.append(span({'class':'hint','data-dsh-css':样式模块},
                分享选项工具.获取文案(译函数,'dialog.capabilities.noReadable')))
        if 有可写 is not True:
            子节点.append(span({'class':'hint','data-dsh-css':样式模块},
                分享选项工具.获取文案(译函数,'dialog.capabilities.noWritable')))
        摘要类='testWarn' if 过期 else ('hint' if 层级=='none' else 'testOk')
        子节点.append(span({'class':摘要类,'data-dsh-css':样式模块},
            自身.摘要(译函数,层级,过期,可读数,可写数)))
        return div({'class':'capabilities','data-dsh-css':样式模块},*子节点)
