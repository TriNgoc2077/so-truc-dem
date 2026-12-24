class_name PhotoRecord
extends RefCounted

enum Verdict {PENDING, REPORT, ALBUM}

var id: int
var image: Image
var anomaly_ids: Array[StringName] = []
var verdict: Verdict = Verdict.PENDING
