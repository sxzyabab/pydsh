'包与行的画稿、详情页的功能预览，以及元信息诊断'
from __future__ import annotations
lazy from pywebbridge.元素 import img,p,元素
lazy from ..ui_基础界面组件 import 插件画稿子智能体,插件画稿默认
lazy from .常量 import 卡片画稿尺寸,行画稿尺寸,样式模块

__all__=['包画稿','包预览','元数据错误']


class 元数据错误(p):
    'Host 的元信息诊断。调用方先判空再建'

    def __init__(自身,错误:object):
        super().__init__({
            'data-dsh-css':样式模块,
            'class':'reason',
            'role':'status',
            'data-package-meta-error':'',
        },f'包元信息错误：{错误}')


class 包画稿(元素):
    '包或行的图。解码失败就换默认画稿'

    def __init__(自身,属性:dict):
        '只记份额，不建节点。row 只有 True 才算行，size 缺席用行或卡片尺寸'
        是行=属性.get('row') is True
        if 'size' in 属性:
            尺寸=属性['size']
        elif 是行:
            尺寸=行画稿尺寸
        else:
            尺寸=卡片画稿尺寸
        自身.是行=是行
        自身.尺寸=尺寸
        自身.地址=属性.get('src')
        自身.失败源=属性.get('失败源')
        自身.记失败=属性.get('记失败')
        super().__init__({})

    def 建(自身)->包画稿:
        '旧调用点要把描述当组件取根；描述本身就是根'
        return 自身

    def 构建(自身)->object:
        '有地址且没失败就画 img，否则画默认或子智能体稿'
        地址=自身.地址
        if 地址 is None or 地址==自身.失败源:
            类=插件画稿子智能体 if 自身.是行 else 插件画稿默认
            return 类(自身.尺寸)
        return img({
            'class':'packageImage',
            'data-dsh-css':样式模块,
            'src':地址,
            'width':自身.尺寸,
            'height':自身.尺寸,
            'alt':'',
            '出错时':自身.加载出错,
        })

    def 加载出错(自身,_事件:object=None):
        '这次地址解码失败就记下。记失败缺席则跳过，免得每轮重画同一张坏图'
        if 自身.记失败 is not None:
            自身.记失败(自身.地址)


class 包预览(元素):
    '详情页上的功能预览。失败只在原处说明'

    def __init__(自身,属性:dict):
        '只记份额，不建节点。title 缺席时无障碍名用泛称'
        自身.地址=属性.get('src')
        自身.名称=''
        标题=属性.get('title')
        if 标题 is not None:
            自身.名称=str(标题)
        自身.失败源=属性.get('失败源')
        自身.记失败=属性.get('记失败')
        super().__init__({})

    def 建(自身)->包预览:
        '旧调用点要把描述当组件取根；描述本身就是根'
        return 自身

    def 构建(自身)->object:
        '失败时写出无法显示，否则画图'
        地址=自身.地址
        if 地址 is None or 地址==自身.失败源:
            return p({
                'data-dsh-css':样式模块,
                'class':'reason',
                'role':'status',
            },'无法显示')
        名称=自身.名称
        return img({
            'class':'packagePreview',
            'data-dsh-css':样式模块,
            'src':地址,
            'alt':名称+' 的功能预览' if 名称!='' else '功能预览',
            '出错时':自身.加载出错,
        })

    def 加载出错(自身,_事件:object=None):
        '预览解码失败就记下。记失败缺席则跳过，免得每轮重画同一张坏图'
        if 自身.记失败 is not None:
            自身.记失败(自身.地址)
