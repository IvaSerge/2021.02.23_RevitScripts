import clr
import sys

clr.AddReference('RevitAPI')
from Autodesk.Revit.DB import *

from System.Collections.Generic import List


def element_id_text(rvt_elem):
	"""Element id as text. IntegerValue is what the other scripts in this repo use."""
	if rvt_elem is None:
		return "not created"
	try:
		return str(rvt_elem.Id.IntegerValue)
	except Exception:
		return str(rvt_elem.Id)


class LeaderLeg(object):
	"""One tagged reference and the leader geometry that belongs to it."""

	def __init__(self, reference, end, elbow):
		self.reference = reference
		self.end = end
		self.elbow = elbow


class TagCopier(object):
	"""
		Snapshot of one source tag and, after create(), the tag copied onto the target view.
		Geometry is read once from the source. create() does not read the new tag back.
	"""

	def __init__(self, source_tag):
		self.source_tag = source_tag
		self.created_tag = None
		self.refs = []
		self.has_leader = False
		self.tag_mode = TagMode.TM_ADDBY_CATEGORY
		self.orientation = None
		self.leader_end_condition = None
		self.type_id = None
		self.head_position = None
		self.legs = []
		self.is_read = False

	@property
	def has_elbow(self):
		return any(leg.elbow is not None for leg in self.legs)

	def read(self):
		"""Read the source tag. Ends and elbows are XYZ or None, never False."""
		tag = self.source_tag
		try:
			self.refs = list(tag.GetTaggedReferences())
			self.has_leader = tag.HasLeader
			self.tag_mode = TagMode.TM_ADDBY_CATEGORY
			self.orientation = tag.TagOrientation
			self.leader_end_condition = tag.LeaderEndCondition
			self.type_id = tag.GetTypeId()
			self.head_position = tag.TagHeadPosition
			self.legs = [self._read_leg(tag, reference) for reference in self.refs]
			self.is_read = True
		except Exception as ex:
			self._fail(ex)

	def create(self, doc, view_id):
		"""Create the new tag from the snapshot. Does not read the new element."""
		if not self.is_read:
			self._fail(Exception("Call read() before create()"))
		if not self.refs:
			self._fail(Exception("Tag has no references"))
		try:
			self.created_tag = IndependentTag.Create(
				doc,
				view_id,
				self.refs[0],
				self.has_leader,
				self.tag_mode,
				self.orientation,
				self.head_position,
			)
			return self.created_tag
		except Exception as ex:
			self._fail(ex)

	def update(self):
		"""Write the snapshot onto the tag created in this transaction."""
		if self.created_tag is None:
			self._fail(Exception("Call create() before update()"))
		tag = self.created_tag
		doc = tag.Document
		try:
			if len(self.refs) > 1:
				extra_refs = List[Reference]()
				for reference in self.refs[1:]:
					extra_refs.Add(reference)
				tag.AddReferences(extra_refs)

			Element.ChangeTypeId(
				doc,
				List[ElementId]([tag.Id]),
				self.type_id)

			tag.TagHeadPosition = self.head_position
			tag.HasLeader = self.has_leader
			tag.LeaderEndCondition = self.leader_end_condition

			if not self.has_leader:
				return

			for leg in self.legs:
				if leg.end is not None:
					tag.SetLeaderEnd(leg.reference, leg.end)
				if leg.elbow is not None:
					tag.SetLeaderElbow(leg.reference, leg.elbow)
		except Exception as ex:
			self._fail(ex)

	def _read_leg(self, tag, reference):
		end = None
		elbow = None
		if self.has_leader and self.leader_end_condition == LeaderEndCondition.Free:
			end = tag.GetLeaderEnd(reference)
		if self.has_leader and self._reference_has_elbow(tag, reference):
			elbow = tag.GetLeaderElbow(reference)
		return LeaderLeg(reference, end, elbow)

	def _reference_has_elbow(self, tag, reference):
		# Property on older Revit, method(Reference) on newer.
		has_elbow = tag.HasLeaderElbow
		if callable(has_elbow):
			return has_elbow(reference)
		return bool(has_elbow)

	def _fail(self, ex):
		error_text = "Check tag: " + element_id_text(self.source_tag)
		if self.created_tag is not None:
			error_text += ". New tag: " + element_id_text(self.created_tag)
		error_text += ". " + str(ex)
		print(error_text)
		sys.stdout.flush()
		raise Exception(error_text)

	def __repr__(self):
		return "TagCopier(source={0}, created={1})".format(
			element_id_text(self.source_tag),
			element_id_text(self.created_tag),
		)
