__all__=[
    '草稿附件标识','输入相位表','空输入状态','占位符',
    '输入事件种','输入效应种',
]

草稿附件标识=str#浏览器草稿图 id
输入相位表=('plain','adjudicating','claimed','submitting')
占位符='\ufffc'#U+FFFC 引用位占位

输入事件种=(#机唯一写路径判别标签
    'draft-changed','begin-command','insert-ref','consume-token','set-invalid',
    'undo','redo','paste-begin','paste-upgrade','invalidate-paste','enter',
    'adjudicated','adjudication-failed','submit-settled','send-committed','release',
)

输入效应种=(#外壳执行的效应判别标签
    'adjudicate','begin-submit','default-sink','notice',
)

def 空输入状态():#初值
    '无草稿、无附件、plain、空排队（InboxState next-turn）'
    return {
        'draft':'',
        'attachmentIds':[],
        'draftRev':0,
        'phase':'plain',
        'occurrences':[],
        'queue':[],
    }
