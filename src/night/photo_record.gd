class_name PhotoRecord
extends RefCounted

enum Verdict {PENDING, REPORT, ALBUM}

var id: int
var image: Image
var anomaly_ids: Array[StringName] = []
## Góc ngắm đẹp mà ảnh chụp được, &"" nếu không có.
var viewpoint: StringName = &""
var verdict: Verdict = Verdict.PENDING
