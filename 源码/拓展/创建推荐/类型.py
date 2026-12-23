'页面字段在包内传递。线上键是 slot、customLocation、bundleName、application、initialContent'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from dataclasses import field as 字段默认

__all__=['页面字段','校验问题','校验结果','页面卡片']

槽位=('sidebar-right','page','sidebar-left')
应用态=('applied','restart-required','overridden','failed','cancelled')


@数据类(frozen=True)
class 页面字段:
    '槽名必有。自定位置、包名、应用状态、初始内容没有时为空'
    槽名:str
    自定位置:str|None=None
    包名:str|None=None
    应用:str|None=None
    初始内容:str|None=None

    @classmethod
    def 从原始(类,数据:object)->页面字段:
        '从卡片或决定上的线路字典读出页面字段'
        if type(数据) is not dict:
            raise ValueError('页面字段必须是对象')
        槽名=数据['slot'] if 'slot' in 数据 else None
        自定位置=数据['customLocation'] if 'customLocation' in 数据 else None
        包名=数据['bundleName'] if 'bundleName' in 数据 else None
        应用=数据['application'] if 'application' in 数据 else None
        初始内容=数据['initialContent'] if 'initialContent' in 数据 else None
        return 类(槽名,自定位置,包名,应用,初始内容)

    def 转字典(自身)->dict:
        '写成操作卡片要存的数据。缺席的键不出现'
        数据={'slot':自身.槽名}
        if 自身.自定位置 is not None:
            数据['customLocation']=自身.自定位置
        if 自身.包名 is not None:
            数据['bundleName']=自身.包名
        if 自身.应用 is not None:
            数据['application']=自身.应用
        if 自身.初始内容 is not None:
            数据['initialContent']=自身.初始内容
        return 数据


@数据类(frozen=True)
class 校验问题:
    '一条校验失败。路径是字段名序列'
    路径:tuple
    消息:str

    def 转字典(自身)->dict:
        '操作卡片读 path 与 message'
        return {'path':list(自身.路径),'message':自身.消息}


@数据类
class 校验结果:
    '通过时数据是页面字段。失败时只有问题'
    通过:bool
    数据:object=None
    问题:tuple=()


@数据类
class 页面卡片:
    '一张创建推荐卡在本包里的样子'
    调用标识:str
    阶段:str
    字段:页面字段

    def 转字典(自身)->dict:
        '写成操作卡片记录用的字典'
        卡片={'callId':自身.调用标识,'phase':自身.阶段}
        卡片.update(自身.字段.转字典())
        return 卡片
