'''设备信息卡：当前页的浏览器描述，以及设备中心目录里的每一台设备。

描述是纯函数：只读份额与服务，不建树、不改状态、不碰 DOM。
页面描述在装配时读一次放进份额，渲染里不再碰窗口。
'''
from pywebbridge.元素 import div, span
from ..ui_基础界面组件 import 组件
from ...宿主.设备中心 import 设备目录变了
from .样式_设备信息 import 样式模块, 所有样式

__all__=['设备信息卡','读设备行','在场句','是缺席']

种类中文={'phone':'手机','browser':'浏览器','desktop':'桌面','ssh':'远程','unknown':'未知设备'}

平台显示名={'macos':'macOS','ios':'iOS','android':'Android','windows':'Windows',
    'linux':'Linux','chromeos':'Chrome OS'}

在场中文={'live':'在线','disconnected':'已断开','pending':'待审批',
    'preparing':'准备中','unknown':'状态未知'}

字段名称=(
    ('platform','系统'),
    ('browserName','浏览器'),
    ('browserVersion','浏览器版本'),
    ('osVersion','系统版本'),
    ('formFactor','设备类别'),
    ('model','型号'),
)

形态中文={'desktop':'桌面','mobile':'手机','tablet':'平板','tv':'电视',
    'xr':'扩展现实','automotive':'车载','watch':'手表','eink':'墨水屏'}


def 是缺席(值):
    '桥值里的 undefined 与 None 都算没有值'
    if 值 is None:
        return True
    return type(值).__name__=='Undefined'


def 在场句(状态表):
    '把一条设备的状态表折成一句在场描述。网关在线优先，其余取第一条'
    if not isinstance(状态表,(list,tuple)) or len(状态表)==0:
        return '状态未知'
    for 一条 in 状态表:
        if isinstance(一条,dict) and 一条.get('source')=='dsh/gateway' and 一条.get('status')=='live':
            return 在场中文['live']
    for 一条 in 状态表:
        if isinstance(一条,dict):
            return 在场中文.get(一条.get('status'),'状态未知')
    return '状态未知'


def 读设备行(行):
    '把目录里的一行收成卡片要显示的一份值'
    if not isinstance(行,dict):
        return {'标识':None,'标题':'未知设备','副题':None,'在场':'状态未知','当前':False}
    种类=行.get('kind')
    标题=种类中文.get(种类,str(种类) if 种类 is not None else '未知设备')
    型号=行.get('model')
    浏览器=行.get('browser')
    平台=行.get('platform')
    显示平台=None if 平台 is None else 平台显示名.get(str(平台).lower(),平台)
    副题=None
    if 是缺席(型号) is not True:
        副题=str(型号)
    elif isinstance(浏览器,dict) and 浏览器.get('name') is not None:
        副题=str(浏览器['name'])
        版本=浏览器.get('version')
        if 是缺席(版本) is not True:
            副题=副题+' '+str(版本)
    elif 显示平台 is not None:
        副题=str(显示平台)
    return {
        '标识':行.get('id'),
        '标题':标题,
        '副题':副题,
        '在场':在场句(行.get('states')),
        '当前':False,
    }


class 设备信息卡(组件):
    '设备信息一行：当前页的描述在上，目录里每一台设备各一行'
    __样式表__=所有样式
    必需份额=('本页',)
    __监听事件__=(设备目录变了,)

    def 渲染(自身):
        '标题、页面描述几行，再接下目录里的设备。整棵描述一次算完'
        子=[div({'class':'title','data-dsh-css':样式模块},'设备信息')]
        子.extend(自身.画本页())
        子.append(div({'class':'divider','data-dsh-css':样式模块}))
        子.extend(自身.画目录())
        return div({'class':'group','data-dsh-css':样式模块},*子)

    def 画本页(自身):
        '这一页读得到的描述。读不到的字段写明原因'
        本页=自身.属性['本页']
        缺失=本页.get('missing')
        行=[]
        for 键,名称 in 字段名称:
            值=本页.get(键)
            if 是缺席(值):
                码=缺失.get(键) if isinstance(缺失,dict) else None
                文本='没有这个接口' if 码=='unsupported' else '读不到'
            elif 键=='platform':
                文本=平台显示名.get(str(值).lower(),值)
            elif 键=='formFactor':
                文本=形态中文.get(值,值)
            else:
                文本=值
            行.append(自身.画一行('本机页面·'+名称,str(文本)))
        return 行

    def 画目录(自身):
        '设备中心的目录。目录没挂上或读不到时给一句说明'
        目录服务=自身.属性.get('目录')
        if 目录服务 is None:
            return [自身.画一行('设备目录','这一棵树没有挂设备中心')]
        目录=目录服务.列设备(None)
        设备=目录.get('devices') if isinstance(目录,dict) else None
        if not isinstance(设备,(list,tuple)):
            return [自身.画一行('设备目录','读不到')]
        当前=目录.get('currentDeviceId')
        行=[]
        for 一条 in 设备:
            收=读设备行(一条)
            if 当前 is not None and 收['标识']==当前:
                收['当前']=True
            行.append(自身.画设备(收))
        if len(行)==0:
            行.append(自身.画一行('设备目录','还没有登记设备'))
        return 行

    def 画一行(自身,名,值):
        '左边名字，右边值'
        return div({'class':'row','data-dsh-css':样式模块},
            span({'class':'label','data-dsh-css':样式模块},名),
            span({'class':'value','data-dsh-css':样式模块},值),
        )

    def 画设备(自身,收):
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
