'团队任务的类型化形状。持久化仍是 JSON 字典，字段名与线协议一致，只在进出投影时互转'
from dataclasses import dataclass as 数据类,replace,asdict

__all__=['团队任务','任务从载荷','任务到载荷']

可删除状态='deleted'


def 任务从载荷(载荷):
    '把一份持久化任务字典读成任务对象。ownerName 只在有 ownerId 时带上'
    return 团队任务(
        id=载荷['id'],
        revision=载荷['revision'],
        subject=载荷['subject'],
        description=载荷['description'],
        status=载荷['status'],
        blockedBy=tuple(载荷.get('blockedBy',())),
        writeScopes=tuple(载荷.get('writeScopes',())),
        ownerId=载荷.get('ownerId'),
        ownerName=载荷.get('ownerName'),
    )


def 任务到载荷(任务):
    '把任务对象写回持久化字典。缺席的可选字段不写键'
    载荷=asdict(任务)
    载荷['blockedBy']=list(任务.blockedBy)
    载荷['writeScopes']=list(任务.writeScopes)
    for 键 in ('ownerId','ownerName'):
        if 载荷[键] is None:
            del 载荷[键]
    return 载荷


@数据类(frozen=True)
class 团队任务:
    '一条 Team 任务的不可变快照。改一条就造一份新的'
    id:str
    revision:int
    subject:str
    description:str
    status:str
    blockedBy:tuple
    writeScopes:tuple
    ownerId:str|None=None
    ownerName:str|None=None

    def 改(自身,**变化):
        '造一份改了若干字段的新快照。ownerName 只随 ownerId 一起出现'
        下一=replace(自身,**变化)
        if 下一.ownerId is None and 下一.ownerName is not None:
            raise ValueError('任务归属组合不合法：'+repr(下一))
        return 下一

    def 去所有者(自身):
        '清掉所有者，回到无主状态'
        return 自身.改(ownerId=None,ownerName=None)

    def 是删除(自身):
        '这条任务是否已删除'
        return 自身.status==可删除状态
