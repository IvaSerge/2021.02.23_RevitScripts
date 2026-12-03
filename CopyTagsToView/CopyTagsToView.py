import clr
import sys

dir_path = IN[0].DirectoryName  # type: ignore
sys.path.append(dir_path)


# ================ Revit imports
clr.AddReference('RevitAPI')
from Autodesk.Revit.DB import *

clr.AddReference('RevitAPIUI')
from Autodesk.Revit.UI import *

clr.AddReference("RevitServices")
from RevitServices.Persistence import DocumentManager
from RevitServices.Transactions import TransactionManager

# ================ Python imports
from importlib import reload

# ================ local imports
import toolsrvt
reload(toolsrvt)
from toolsrvt import *

import tag_copier
reload(tag_copier)
from tag_copier import TagCopier

##########
# I do not remember, why I wronte the approach for copy tag from other document.
# Will remain here as example
##########

# def get_tag_by_doc_and_tagged_id(_doc, view_name, rvt_elem):
# 	outlist = []
# 	elem_in_doc = find_inst_in_other_doc(_doc, rvt_elem)
# 	view_from = inst_by_cat_strparamvalue(_doc, BuiltInCategory.OST_Views, BuiltInParameter.VIEW_NAME, view_name, False)[0]
#
# 	# get tags on view
# 	tags_on_view = FilteredElementCollector(_doc, view_from.Id).\
# 		OfCategory(BuiltInCategory.OST_ElectricalFixtureTags).\
# 		OfClass(IndependentTag).\
# 		WhereElementIsNotElementType().\
# 		ToElements()
# 	for tag in tags_on_view:
# 		tagged_elems = tag.GetTaggedElementIds()
# 		check_elements = [i.HostElementId == elem_in_doc.Id for i in tagged_elems]
# 		if any(check_elements):
# 			outlist.append(tag)
# 	return outlist

# def find_inst_in_other_doc(_doc, rvt_elem):
# 	"""
# 		Fine the instance of the same family and type with the same location in other document
# 	"""
# 	elem_symbol_id = rvt_elem.Symbol.Id
# 	elem_insert_point = rvt_elem.Location.Point
# 	# filter_instance = FamilyInstanceFilter(_doc, elem_symbol_id)
# 	filter_box = BoundingBoxContainsPointFilter(elem_insert_point, 0.1)
# 	# filter_logical_and = LogicalAndFilter(filter_instance, filter_box)
# 	other_element = FilteredElementCollector(_doc).\
# 		OfCategory(BuiltInCategory.OST_ElectricalFixtures).\
# 		WhereElementIsNotElementType().\
# 		WherePasses(filter_box).\
# 		FirstElement()
# 	return other_element

# # Get tags from nearest opened doc
# documents = uiapp.Application.Documents
# view_name = "BER-GF-SE-DU-1F-DR-EF-TSLA-1000-001 - ELECTRICAL FACILITY 1F"
# other_doc = [i for i in documents if i.Title != doc.Title][0]
# tags_in_other_doc = list()
# for rvt_elem in rvt_elems:
# 	tags_found = get_tag_by_doc_and_tagged_id(other_doc, view_name, rvt_elem)
# 	if tags_found:
# 		tags_in_other_doc.extend([[i_tag, rvt_elem] for i_tag in tags_found])
# rvt_elems = tags_in_other_doc


def unwrap(_item):
	if isinstance(_item, list):
		return process_list(unwrap, _item)
	else:
		return [UnwrapElement(_item)]  # type: ignore

# ================ GLOBAL VARIABLES
doc = DocumentManager.Instance.CurrentDBDocument
uiapp = DocumentManager.Instance.CurrentUIApplication
uidoc = uiapp.ActiveUIDocument
view = doc.ActiveView
reload_var = IN[1]  # type: ignore
in_elem = IN[2]  # type: ignore

if in_elem:
	rvt_elems = unwrap(in_elem)
else:
	# Get the selection from the active view
	selection = uidoc.Selection
	selected_ids = selection.GetElementIds()
	selected_elements = [doc.GetElement(id) for id in selected_ids]
	rvt_elems = selected_elements

# Create a copier per tag and read the source snapshot.
copiers = []
for elem in rvt_elems:
	copier = TagCopier(elem)
	copier.read()
	copiers.append(copier)

# =========Start transaction
TransactionManager.Instance.EnsureInTransaction(doc)

for copier in copiers:
	copier.create(doc, view.Id)
	copier.update()

# =========End transaction
TransactionManager.Instance.TransactionTaskDone()

OUT = copiers
