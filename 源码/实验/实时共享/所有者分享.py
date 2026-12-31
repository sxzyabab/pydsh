'所有者页调用的 liveshareShares。方法名保持英文，拒绝仍带着 Host 的码'
from __future__ import annotations
__all__=['所有者分享工具']


方法名=frozendict({
    'create':'创建','list':'列表','stop':'停止','updatePermissions':'更新权限',
    'setCapabilities':'设置能力','capabilities':'能力','relay':'中继','setRelay':'设置中继',
    'identity':'身份','audit':'审计','testRelay':'测试中继','testPublish':'测试发布',
})


class 所有者分享工具:
    '所有者页对 liveshareShares 的调用与字段读取'
    @staticmethod
    def 调用分享(分享:object,方法:str,参数:object=None)->object:
        '调用同一上下文上的分享方法。调用方仍用英文协议名'
        调用名=方法名.get(方法,方法)
        函数=getattr(分享,调用名)
        if 参数 is None:
            return 函数()
        return 函数(参数)

    @staticmethod
    def 读远程(结果:object)->tuple:
        '直接调用的结果就是值。旧信封仍拆开 ok、value、error'
        if isinstance(结果,dict) and 'value' in 结果 and 'shareId' not in 结果 and 'shares' not in 结果:
            return 结果.get('ok') is True,结果.get('value'),结果.get('error')
        if not isinstance(结果,dict) and hasattr(结果,'ok') and hasattr(结果,'value'):
            return getattr(结果,'ok',False) is True,getattr(结果,'value',None),getattr(结果,'error',None)
        return True,结果,None

    @staticmethod
    def 字段(来源:object,字段名:str)->object:
        '字典或对象上的一个字段。没有就是 None'
        if isinstance(来源,dict):
            return 来源.get(字段名)
        if 来源 is None:
            return None
        return getattr(来源,字段名,None)

    @staticmethod
    def 错误码(错误:object)->object:
        'Host 错误上的 code'
        return 所有者分享工具.字段(错误,'code')
