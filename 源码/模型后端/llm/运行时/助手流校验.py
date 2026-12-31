'助手流记录与时间戳校验：整数、可逆间隙与游程键集'
from __future__ import annotations
lazy from ....基础设施.通用工具 import 是否整值数
lazy from ....工具.值 import json值工具,字段要求工具

__all__=()

class 助手流校验工具:
    '助手流记录与时间戳的校验与无损快照'
    @staticmethod
    def 校验整数时间(值:object)->int:
        '校验助手流时间戳'
        try:
            return 字段要求工具.是整值数(值)
        except ValueError:
            raise TypeError('助手流时间必须是整数，实际为 '+str(值)) from None

    @staticmethod
    def 校验非负整数下标(值:object,标签:str)->int:
        '校验非负整数下标'
        try:
            return 字段要求工具.是非负整数(值)
        except ValueError:
            raise TypeError(标签+' 的 index 必须是非负整数') from None

    @staticmethod
    def 快照块(块:object)->dict:
        '''无损快照流块。
        三种高频增量只含标量字段，按精确键集与标量类型直接抄一份；其余块仍走 JSON
        '''
        if type(块) is dict:#只对普通 dict 走快路径
            下标=块.get('index')
            if type(下标) is int:
                类型=块.get('type')
                if 类型=='text-delta' or 类型=='reasoning-delta':
                    if len(块)==3 and type(块.get('text')) is str:
                        return {'type':类型,'index':下标,'text':块['text']}
                elif 类型=='tool-call-delta':
                    调用号=块.get('id')
                    参数=块.get('argumentsDelta')
                    名字=块.get('name')
                    if (len(块)==5 and type(调用号) is str
                            and type(参数) is str):#无 name
                        return {'type':类型,'index':下标,'id':调用号,'argumentsDelta':参数}
                    if (len(块)==6 and type(调用号) is str
                            and type(参数) is str and type(名字) is str):#带 name
                        return {'type':类型,'index':下标,'id':调用号,
                            'argumentsDelta':参数,'name':名字}
                elif 类型=='block-start':
                    块类型=块.get('blockType')
                    if len(块)==3 and type(块类型) is str:
                        return {'type':类型,'index':下标,'blockType':块类型}
        try:
            return json值工具.快照json值(块)
        except ValueError:
            raise TypeError('助手流分块必须能无损序列化为 JSON') from None

    @staticmethod
    def 计算整数间隙(前:int,后:int)->int|None:
        '可逆时间差；不可表示则 None'
        间隙=后-前
        if (not 是否整值数(间隙)) or 前+间隙!=后:#差不能精确往返就不能并进游程
            return None
        return int(间隙)

    @staticmethod
    def 校验精确键(记录:dict,键列表:list,标签:str):
        '记录键集必须恰好等于给定键列表'
        if len(记录)!=len(键列表) or any(字段名 not in 记录 for 字段名 in 键列表):
            raise TypeError(标签+' 助手流记录必须恰好包含 '+', '.join(键列表))

    @staticmethod
    def 校验字符串数组(值:object,标签:str)->list:
        '校验字符串数组'
        if not isinstance(值,list) or any(not isinstance(成员,str) for 成员 in 值):
            raise TypeError(标签+' 必须是字符串数组')
        return 值

    @staticmethod
    def 校验游程(记录:dict,成员数:int,标签:str):
        '校验打包游程的时间与下标'
        助手流校验工具.校验整数时间(记录['time0'])
        助手流校验工具.校验非负整数下标(记录['index'],标签)
        时间差=记录['dt']
        if not isinstance(时间差,list) or any(not 是否整值数(值) for 值 in 时间差):
            raise TypeError(标签+' 的 dt 必须只含整数')
        if len(时间差)!=成员数-1:
            raise TypeError(标签+' 的 dt 长度必须比成员少 1')
        时间=记录['time0']
        for 间隙 in 时间差:
            时间=时间+间隙
            if not 是否整值数(时间):
                raise TypeError(标签+' 的成员时间必须保持为整数')

    @staticmethod
    def 校验记录(值:object)->dict:
        '校验一条助手流记录'
        if not isinstance(值,dict):
            raise TypeError('助手流记录必须是对象')
        类型=值.get('type')
        #文本和推理游程键集固定，文本不得为空
        if 类型=='text-chunks' or 类型=='reasoning-chunks':
            助手流校验工具.校验精确键(值,['type','time0','index','dt','texts'],类型)
            文本=助手流校验工具.校验字符串数组(值['texts'],类型+' texts')
            if len(文本)==0:
                raise TypeError(类型+' 的文本不得为空')
            助手流校验工具.校验游程(值,len(文本),类型)
            return 值
        #工具调用游程有 name 时多一个键
        if 类型=='tool-call-chunks':
            if 'name' in 值:
                键列表=['type','time0','index','dt','id','name','args']
            else:
                键列表=['type','time0','index','dt','id','args']
            助手流校验工具.校验精确键(值,键列表,类型)
            参数=助手流校验工具.校验字符串数组(值['args'],'tool-call-chunks args')
            if len(参数)==0:
                raise TypeError('tool-call-chunks 的 args 不得为空')
            if not isinstance(值.get('id'),str) or len(值['id'])==0:
                raise TypeError('tool-call-chunks 的 id 必须是非空字符串')
            if 'name' in 值 and (not isinstance(值['name'],str) or len(值['name'])==0):
                raise TypeError('tool-call-chunks 的 name 必须是非空字符串')
            助手流校验工具.校验游程(值,len(参数),类型)
            return 值
        #原始块单独校验时间，再做无损快照
        if 类型=='chunk':
            助手流校验工具.校验精确键(值,['type','time','chunk'],'chunk')
            时间=助手流校验工具.校验整数时间(值['time'])
            块值=值['chunk']
            if not isinstance(块值,dict):
                raise TypeError('助手流原始分块必须是无损 JSON 对象')
            try:
                块=助手流校验工具.快照块(块值)
            except TypeError as 错误:
                raise TypeError('助手流原始分块必须是无损 JSON 对象') from 错误
            return {'type':'chunk','time':时间,'chunk':块}
        raise TypeError('不支持的助手流记录 '+repr(类型))
