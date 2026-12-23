'''设备信息卡：当前页的浏览器描述，以及设备中心目录里的每一台设备。

描述是纯函数：只读份额与服务，不建树、不改状态、不碰 DOM。
页面描述在装配时读一次放进份额，渲染里不再碰窗口。
'''
from __future__ import annotations
from pywebbridge.元素 import div, span
from ..ui_基础界面组件 import 组件
from ...宿主.设备中心 import 设备目录变了,设备目录行
from .样式_设备信息 import 样式模块, 所有样式

__all__=['设备信息卡','读设备行','在场句','是缺席']


def 是缺席(值:object)->bool:
    '桥值里的 undefined 与 None 都算没有值'
    if 值 is None:
        return True
    return type(值).__name__=='Undefined'


def 在场句(状态表:object)->str:
    '把一条设备的状态表折成一句在场描述。网关在线优先，其余取第一条'
    if not isinstance(状态表,(list,tuple)) or len(状态表)==0:
        return '状态未知'
    for 一条 in 状态表:
        if 一条.来源=='dsh/gateway' and 一条.状态=='live':
            return '在线'
    for 一条 in 状态表:
        状态=一条.状态
        if 状态=='live':
            return '在线'
        if 状态=='disconnected':
            return '已断开'
        if 状态=='pending':
            return '待审批'
        if 状态=='preparing':
            return '准备中'
        return '状态未知'
    return '状态未知'


def 读设备行(行:设备目录行)->dict:
    '把目录里的一行收成卡片要显示的一份值'
    种类=行.种类
    if 种类=='phone':
        标题='手机'
    elif 种类=='browser':
        标题='浏览器'
    elif 种类=='desktop':
        标题='桌面'
    elif 种类=='ssh':
        标题='远程'
    elif 种类=='unknown':
        标题='未知设备'
    else:
        标题=str(种类) if 种类 is not None else '未知设备'
    型号=行.型号
    浏览器=行.浏览器
    平台=行.平台
    if 平台 is None:
        显示平台=None
    elif str(平台).lower()=='macos':
        显示平台='macOS'
    elif str(平台).lower()=='ios':
        显示平台='iOS'
    elif str(平台).lower()=='android':
        显示平台='Android'
    elif str(平台).lower()=='windows':
        显示平台='Windows'
    elif str(平台).lower()=='linux':
        显示平台='Linux'
    elif str(平台).lower()=='chromeos':
        显示平台='Chrome OS'
    else:
        显示平台=平台
    副题=None
    if 是缺席(型号) is not True:
        副题=str(型号)
    elif 浏览器 is not None and 浏览器.名称 is not None:
        副题=str(浏览器.名称)
        版本=浏览器.版本
        if 是缺席(版本) is not True:
            副题=副题+' '+str(版本)
    elif 显示平台 is not None:
        副题=str(显示平台)
    return {
        '标识':行.标识,
        '标题':标题,
        '副题':副题,
        '在场':在场句(行.状态),
        '当前':False,
    }


class 设备信息卡(组件):
    '设备信息一行：当前页的描述在上，目录里每一台设备各一行'
    __样式表__=所有样式
    必需份额=('本页',)
    __监听事件__=(设备目录变了,)

    def 渲染(自身)->object:
        '标题、页面描述几行，再接下目录里的设备。整棵描述一次算完'
        子=[div({'class':'title','data-dsh-css':样式模块},'设备信息')]
        子.extend(自身.画本页())
        子.append(div({'class':'divider','data-dsh-css':样式模块}))
        子.extend(自身.画目录())
        return div({'class':'group','data-dsh-css':样式模块},*子)

    def 画本页(自身)->list:
        '这一页读得到的描述。读不到的字段写明原因'
        本页=自身.属性['本页']

        def 缺失文本(取值:object)->object:
            '这个字段缺席时写原因'
            if 本页.无接口 is True:
                return '没有这个接口'
            if 取值 is None:
                return '读不到'
            return 取值

        值=本页.平台
        if 是缺席(值):
            文本=缺失文本(值)
        elif str(值).lower()=='macos':
            文本='macOS'
        elif str(值).lower()=='ios':
            文本='iOS'
        elif str(值).lower()=='android':
            文本='Android'
        elif str(值).lower()=='windows':
            文本='Windows'
        elif str(值).lower()=='linux':
            文本='Linux'
        elif str(值).lower()=='chromeos':
            文本='Chrome OS'
        else:
            文本=值
        行=[自身.画一行('本机页面·系统',str(文本))]
        行.append(自身.画一行('本机页面·浏览器',str(缺失文本(本页.浏览器名))))
        行.append(自身.画一行('本机页面·浏览器版本',str(缺失文本(本页.浏览器版本))))
        行.append(自身.画一行('本机页面·系统版本',str(缺失文本(本页.系统版本))))
        值=本页.形态
        if 是缺席(值):
            文本=缺失文本(值)
        elif 值=='desktop':
            文本='桌面'
        elif 值=='mobile':
            文本='手机'
        elif 值=='tablet':
            文本='平板'
        elif 值=='tv':
            文本='电视'
        elif 值=='xr':
            文本='扩展现实'
        elif 值=='automotive':
            文本='车载'
        elif 值=='watch':
            文本='手表'
        elif 值=='eink':
            文本='墨水屏'
        else:
            文本=值
        行.append(自身.画一行('本机页面·设备类别',str(文本)))
        行.append(自身.画一行('本机页面·型号',str(缺失文本(本页.型号))))
        return 行

    def 画目录(自身)->list:
        '设备中心的目录。目录没挂上或读不到时给一句说明'
        目录服务=自身.属性.get('目录')
        if 目录服务 is None:
            return [自身.画一行('设备目录','这一棵树没有挂设备中心')]
        目录=目录服务.列设备(None)
        设备=目录.设备
        当前=目录.当前设备标识
        行=[]
        for 一条 in 设备:
            收=读设备行(一条)
            if 当前 is not None and 收['标识']==当前:
                收['当前']=True
            行.append(自身.画设备(收))
        if len(行)==0:
            行.append(自身.画一行('设备目录','还没有登记设备'))
        return 行

    def 画一行(自身,名称:str,取值:object)->object:
        '左边名字，右边值'
        return div({'class':'row','data-dsh-css':样式模块},
            span({'class':'label','data-dsh-css':样式模块},名称),
            span({'class':'value','data-dsh-css':样式模块},取值),
        )

    def 画设备(自身,收:dict)->object:
        '一台设备：标题、在场状态，必要时加本机标记与副题'
        子=[
            span({'class':'label','data-dsh-css':样式模块},收['标题']),
            span({'class':'presence','data-dsh-css':样式模块,
                'data-live':'true' if 收['在场']=='在线' else 'false'},收['在场']),
        ]
        if 收['当前'] is True:
            子.append(span({'class':'current','data-dsh-css':样式模块},'本机'))
        行子=[div({'class':'devTitle','data-dsh-css':样式模块},*子)]
        if 收['副题'] is not None:
            行子.append(div({'class':'devSub','data-dsh-css':样式模块},收['副题']))
        return div({'class':'dev','data-dsh-css':样式模块},*行子)
