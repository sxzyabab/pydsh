'选择输入设备，并在页面还开着时预览电平'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import math
lazy from pywebbridge.元素 import div,label,option,select,span
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...工具.线程调度 import 线程调度器#点亮与回页刷新走进程内定时堆
lazy from .异常 import 录制错误
lazy from .麦克风设备 import 麦克风设备,麦克风变了
lazy from .音频 import 音频工具
lazy from .故障文本 import 失败文本工具
lazy from .样式_语音输入 import 样式模块,所有样式

__all__=['麦克风选择器','输入电平']


class 字段工具:
    '从字典或对象上读同名字段'

    @staticmethod
    def 读取字段(对象:object,字段名:str,默认:object=None)->object:
        '字典用键，对象用同名属性'
        if 对象 is None:
            return 默认
        if isinstance(对象,dict):
            return 对象[字段名] if 字段名 in 对象 else 默认
        return getattr(对象,字段名,默认)


class 设备选项(option):
    '一只设备的选项。系统行、不可用和无名设备按原来的中文表取名'
    def __init__(自身,设备:dict,序号:int,标识:str,已选:麦克风设备):
        '按设备、它在列表里的位置和当前选择算出显示名与属性'
        设备标识=设备.get('id') or ''
        if 设备标识=='':#系统行
            if 设备.get('label'):#知道默认设备的名字
                名字='系统默认（'+str(设备.get('label'))+'）'
            else:#还不知道
                名字='系统默认'
        else:#具体设备
            标签字=设备.get('label') or ''
            if 标签字=='' and 设备标识==标识:#用偏好里留下的名字
                标签字=已选.标签 or ''
            if 标签字=='':#仍然没有名字
                if 序号>0:#不是第一行
                    名字='麦克风 '+str(序号)
                else:#当前选中但没有名字
                    名字='麦克风'
            else:#有名字
                名字=标签字
        属性={'value':设备标识}
        if 设备.get('unavailable') is True:#不可用
            名字=名字+' — '+'不可用'
            属性['disabled']=True
        if 设备标识==标识:#与当前选择一致
            属性['selected']=True
        super().__init__(属性,名字)


class 电平格(span):
    '八格里的一个格'
    def __init__(自身,点亮:bool):
        '点亮与否只写 data-active'
        super().__init__({'data-active':'true' if 点亮 else 'false'})


class 输入电平(组件):
    '八格电平。不录音，只显示当前预览的响度'
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '只存份额和点亮状态'
        super().__init__(属性)
        自身.点亮=0#当前点亮几格
        自身.录音=None#当前动画对应的采集
        自身.计时=None#刷新间隔

    def 渲染(自身)->object:
        '外壳与八格。换了预览就从零开始，没有预览就停掉间隔'
        录音=自身.属性.get('recording')
        if 录音 is not 自身.录音:
            自身.录音=录音
            自身.点亮=0
            if 自身.计时 is not None:
                自身.计时()
                自身.计时=None
        if 自身.录音 is not None and 自身.计时 is None:
            自身.计时=线程调度器.排间隔(30,自身.推进)
        格列=[]
        序号=0
        while 序号<8:
            格列.append(电平格(序号<自身.点亮))
            序号=序号+1
        return span({
            'class':'inputLevel','data-dsh-css':样式模块,'role':'img',
            'aria-label':自身.属性.get('label') or '',
        },*格列)

    def 推进(自身):
        '按分贝算出点亮几格，变了才刷新'
        录音=自身.属性.get('recording')
        振幅=0
        if 录音 is not None:
            振幅=录音.振幅()
        if 振幅<0.00001:#避免对数零
            振幅=0.00001
        分贝=20*math.log10(振幅)
        比例=(分贝+60)/60#映到 0 到 1
        if 比例<0:
            比例=0
        if 比例>1:
            比例=1
        数量=int(math.ceil(比例*8))
        if 数量!=自身.点亮:
            自身.点亮=数量
            自身.刷新()

    def 拆除(自身):
        '停掉点亮，再走基类拆除'
        if 自身.计时 is not None:
            自身.计时()
            自身.计时=None
        super().拆除()


class 麦克风选择器(组件):
    '列出输入设备，并在页面可见时预览电平'
    __样式表__=所有样式
    需要页面能力=True#设备列举、预览与页面可见性都走窄门面
    需要真节点=True#设备列举要这一页的窗口
    必需份额=('麦克风设备',)

    def __init__(自身,属性:dict):
        '只存份额与预览状态，设备行由描述与子组件表达'
        super().__init__(属性)
        自身.已选=麦克风设备()#这一轮效果看到的选择
        自身.设备列表=[]
        自身.预览=None#正在预览的采集
        自身.错误=None
        自身.采集=None#效果里的那一次
        自身.媒体=None#mediaDevices
        自身.枚举=0#丢掉过期的枚举
        自身.已挂标识=None#效果对应的设备 id
        自身.已挂创建=None#效果对应的工厂
        自身.已听设备=False#devicechange
        自身.设备变化句柄=自身.设备变化#摘监听要用同一个对象
        自身.已听可见=False#visibilitychange
        自身.待刷新=False#排刷新只认一次，避免列表回调堆起来
        初选=自身.读已选()#当前偏好
        初标识=初选.标识
        自身.设备列表=[{
            'id':初标识,
            'label':'' if 初标识=='' else (初选.标签 or ''),
        }]#先放当前这一只

    def 窗口(自身)->object:
        '这一页的窗口。设备列举与预览只从这一处取'
        #原来从 页面能力.会话._窗口 里掏。改声明 需要真节点，拿框架给的窗口份额。
        return 自身.属性['window']

    def 读已选(自身)->麦克风设备:
        '读浏览器记住的设备'
        return 自身.属性['麦克风设备'].读快照()

    def 可见选项(自身,已选:麦克风设备)->list:
        '不可用的设备只在它正是当前选择或系统行时留下'
        标识=已选.标识 or ''
        结果=[]
        for 设备 in 自身.设备列表:
            if (设备.get('unavailable') is not True or
                    设备.get('id')==标识 or 设备.get('id')==''):
                结果.append(设备)
        return 结果

    def 是否缺失(自身,已选:麦克风设备,标识:str)->bool:
        '当前选中的这一只是不是不可用'
        for 设备 in 自身.可见选项(已选):
            if 设备.get('id')==标识:
                return 设备.get('unavailable') is True
        return False

    def 渲染(自身)->object:
        '设备选择框。换了设备或工厂就重摆效果，可以显示电平时挂一颗八格'
        已选=自身.读已选()
        创建=自身.属性.get('createRecording')
        标识=已选.标识 or ''
        if 自身.已挂标识!=标识 or 自身.已挂创建 is not 创建:
            自身.挂效果(已选,创建)
        选项=自身.可见选项(自身.读已选())
        缺失=自身.是否缺失(自身.读已选(),标识)
        选择属性={'id':'voice-input-device'}
        if 自身.预览 != None:#给电平留出右侧空白
            选择属性['class']='deviceSelectMeter'
            选择属性['data-dsh-css']=样式模块
        选择属性['已变更时']=自身.改设备
        选项列=[]
        序号=0
        for 设备 in 选项:
            选项列.append(设备选项(设备,序号,标识,已选))
            序号=序号+1
        字段子=[select(选择属性,*选项列)]
        if 自身.预览 != None and 缺失 is False:#可以显示电平
            电平坑=自身.取坑('电平')
            if 电平坑 != None:
                字段子.append(span({
                    'class':'deviceMeter','data-dsh-css':样式模块,
                },电平坑))
        条子=[
            label({'for':'voice-input-device'},'输入设备'),
            span({'class':'deviceField','data-dsh-css':样式模块},*字段子),
        ]
        if 自身.错误 != None:#预览失败
            条子.append(span({
                'class':'deviceError','data-dsh-css':样式模块,'role':'alert',
            },失败文本工具.失败文本(自身.错误.get('failure'))))
        return div({
            'class':'deviceRow','data-dsh-css':样式模块,
            'data-voice-input-device':'',
        },*条子)

    def 子组件(自身)->tuple:
        '可以显示电平时挂一颗八格'
        return (('电平',输入电平,{
            'recording':自身.预览,
            'label':'麦克风输入电平',
        }),)

    def 释放(自身):
        '关掉预览。关闭失败不挡住刷新'
        采集=自身.采集
        自身.采集=None
        if 采集 is None:
            return
        try:#停轨
            采集.拆除()
        except Exception as 关闭错误:
            关闭错误=None

    def 失败(自身,失败:object):
        '记下预览失败'
        自身.错误={'failure':失败}
        自身.稍后刷新()

    def 稍后刷新(自身):
        '列举可能发生在 渲染 里，直接刷新会自等自己；排到这一轮之后'
        if 自身.待刷新:
            return
        自身.待刷新=True

        def 到点():
            '这一轮结束后再刷'
            自身.待刷新=False
            自身.刷新()

        线程调度器.排微任务(到点)

    def 取得(自身):
        '打开预览。中断后重新枚举'
        创建=自身.已挂创建
        if callable(创建) is False:
            return#不能预览
        录音=创建(自身.窗口())
        自身.采集=录音

        def 中断了(失败:object):
            '预览中途设备断开'
            if 自身.采集 is not 录音:
                return
            自身.释放()
            自身.预览=None
            自身.失败(失败)

        try:#只要分析器，不录音
            录音.预览(中断了)
            if 自身.采集 is not 录音:#已经换了
                return
            自身.预览=录音
            自身.错误=None
            自身.稍后刷新()#拿到标签后再列一次
        except Exception as 失败:
            if 自身.采集 is not 录音:#已经换了
                return
            自身.释放()
            自身.预览=None
            自身.失败(失败)

    def 刷新设备(自身):
        '重新列出音频输入'
        自身.枚举=自身.枚举+1
        请求=自身.枚举
        已选=自身.已选
        标识=已选.标识 or ''
        #向浏览器要音频输入；这次列举过期就直接丢掉
        try:
            if 自身.媒体 == None:
                raise 录制错误('当前浏览器不支持录音，请使用支持麦克风的浏览器。')
            输入=[]
            for 设备 in 音频工具.逐项(自身.媒体.enumerateDevices()):
                if 字段工具.读取字段(设备,'kind')=='audioinput':
                    输入.append(设备)
            if 请求!=自身.枚举:#过期
                return
            已知=len(输入)==0#一台都没有也算已知
            if 已知 is False:
                for 设备 in 输入:
                    if 字段工具.读取字段(设备,'label') not in ('',None):#已经授权
                        已知=True
                        break
            设备缺失=False
            if 标识=='':#系统默认
                设备缺失=len(输入)==0
            elif 已知:
                还在=False
                for 设备 in 输入:
                    if 字段工具.读取字段(设备,'deviceId')==标识:
                        还在=True
                        break
                设备缺失=还在 is False
            系统=None#default 那条
            for 设备 in 输入:
                if 字段工具.读取字段(设备,'deviceId')=='default':
                    系统=设备
                    break
            活动默认=None#正在预览的系统设备
            if 标识=='' and 自身.采集 is not None:
                活动默认=自身.采集.设备信息()
            设备组=字段工具.读取字段(活动默认,'groupId') or 字段工具.读取字段(系统,'groupId')
            物理=None#组里真正的麦克风
            if 设备组:
                for 设备 in 输入:
                    设备标识=字段工具.读取字段(设备,'deviceId')
                    if (字段工具.读取字段(设备,'groupId')==设备组 and
                            设备标识!='default' and
                            设备标识!='communications'):
                        物理=设备
                        break
            默认标签=(字段工具.读取字段(物理,'label') or 字段工具.读取字段(活动默认,'label') or
                字段工具.读取字段(系统,'label') or '')
            选项=[{
                'id':'','label':默认标签,'unavailable':len(输入)==0,
            }]#系统默认永远在第一行
            for 设备 in 输入:
                设备标识=字段工具.读取字段(设备,'deviceId')
                if 设备标识 not in ('',None,'default'):
                    选项.append({
                        'id':设备标识,
                        'label':字段工具.读取字段(设备,'label') or '',
                    })

            def 合并(先前:list)->list:
                '选中的设备不在列表里时，插回原来的位置'
                下一=list(选项)
                if 标识!='' and any(
                        设备项.get('id')==标识 for 设备项 in 下一
                ) is False:
                    已知设备=None
                    位置=-1
                    序号=0
                    for 设备项 in 先前:
                        if 设备项.get('id')==标识:
                            已知设备=设备项
                            位置=序号
                            break
                        序号=序号+1
                    插入于=位置 if 位置>1 else 1#至少插在系统行后面
                    if 位置<1:
                        插入于=1
                    下一.insert(插入于,{
                        'id':标识,
                        'label':'' if 已知设备 is None else (
                            已知设备.get('label') or ''),
                        'unavailable':设备缺失,
                    })
                return 下一

            自身.设备列表=合并(自身.设备列表)
            if 设备缺失:#选中的不在了
                自身.释放()
                自身.预览=None
                自身.错误=None#不把缺失显示成别的错误
                自身.稍后刷新()
            elif (自身.窗口().document.hidden is not True and
                    自身.采集 is None):#页面可见且还没打开
                自身.取得()
            else:
                自身.稍后刷新()
        except Exception as 失败:
            if 请求==自身.枚举:
                自身.失败(失败)

    def 设备变化(自身,事件:object=None):
        '插拔设备后重新列举'
        自身.刷新设备()

    def 可见变化(自身,事件:object=None):
        '页面隐藏就停预览，回来再打开'
        if 自身.窗口().document.hidden:
            自身.释放()
            自身.预览=None
            自身.刷新()
            return
        自身.设备变化()

    def 挂效果(自身,已选:麦克风设备,创建:object):
        '按当前设备和工厂开始列举、预览。设备插拔与页面可见性都挂在页面上'
        自身.拆效果()
        自身.已选=已选
        自身.已挂标识=字段工具.读取字段(已选,'id') or ''
        自身.已挂创建=创建
        自身.媒体=自身.窗口().navigator.mediaDevices
        自身.枚举=0
        自身.采集=None
        自身.预览=None
        自身.错误=None
        if 自身.媒体 != None:
            自身.媒体.addEventListener('devicechange',自身.设备变化句柄)
            自身.已听设备=True
        自身.属性['页面能力'].监听页面事件('visibilitychange',自身.可见变化)
        自身.已听可见=True
        自身.刷新设备()

    def 拆效果(自身):
        '停掉列举和预览'
        if 自身.已听设备 and 自身.媒体 != None:
            自身.媒体.removeEventListener('devicechange',自身.设备变化句柄)
        自身.已听设备=False
        if 自身.已听可见:
            自身.属性['页面能力'].摘页面事件('visibilitychange',自身.可见变化)
            自身.已听可见=False
        自身.释放()
        自身.预览=None
        自身.已挂标识=None#允许下一轮再挂
        自身.已挂创建=None

    def 改设备(自身,事件:object):
        '把选中的 id 和标签交给偏好'
        目标=字段工具.读取字段(事件,'target')
        所选标识=字段工具.读取字段(目标,'value')
        if 所选标识 is None:
            所选标识=''
        设备=None
        for 设备项 in 自身.可见选项(自身.读已选()):
            if 设备项.get('id')==所选标识:
                设备=设备项
                break
        if 设备 is None:
            return#不写
        选择=自身.属性.get('selectMicrophone')
        if callable(选择):
            标识=设备.get('id') or ''
            标签='' if 标识=='' else (设备.get('label') or '')
            选择(麦克风设备(标识=标识,标签=标签))#空 id 不留标签

    def 拆除(自身):
        '停效果，再走基类拆除'
        自身.拆效果()
        super().拆除()
