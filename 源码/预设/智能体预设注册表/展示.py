"""名册行的展示文案。
出厂预设走界面词典，自写元数据不翻译，界面与宿主读同一处。
"""
from dataclasses import dataclass as 数据类

__all__=['是否内置预设','预设展示文本']

@数据类(frozen=True)
class 文案键:
    '出厂预设在界面词典里的名称键和说明键'
    名称键:str
    说明键:str

内置预设文案键={
    'standard':文案键('presetStandardName','presetStandardDescription'),
    'ptc':文案键('presetPtcName','presetPtcDescription'),
    'minimal':文案键('presetMinimalName','presetMinimalDescription'),
    'cordis':文案键('presetCordisName','presetCordisDescription'),
}

def 是否内置预设(预设):
    '出厂预设不发布 name，标识又在内置表里；自己写了 name 的声明自管文案'
    if 'name' in 预设:
        return False
    return 预设['id'] in 内置预设文案键

def 预设展示文本(预设,取文案):
    '内置标识走词典键，用户自写元数据不翻译。取文案 只接受词典键'
    if 是否内置预设(预设):
        键=内置预设文案键[预设['id']]
        return {'name':取文案(键.名称键),'description':取文案(键.说明键)}
    结果={'name':预设['name'] if 'name' in 预设 else 预设['id']}
    if 'description' in 预设:
        结果['description']=预设['description']
    return 结果
