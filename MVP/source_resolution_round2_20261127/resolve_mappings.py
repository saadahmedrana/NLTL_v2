"""Explicit second-pass representation declarations from retained source/schema.
No evaluation labels, candidates, scores or fixtures are consulted here.
"""
from pathlib import Path
import sys,json,copy
W=Path(__file__).resolve().parent;R=W/'project';sys.path.insert(0,str(R/'src'))
from nltlv2.schema import Schema,N
from nltlv2.core import GenerationProject
from rdflib import RDF,RDFS,OWL
s=Schema(GenerationProject(R));path=R/'schema/representation_bindings.json';data=json.loads(path.read_text());bs=data['requirements'];before=copy.deepcopy(bs);notes={};events=[]
def props(rid,owner,names,basis):
 b=bs[rid]
 for p in names.split():
  assert p in s.terms or str(N[p]) in s.terms,(rid,p)
  assert p not in b['owners'] or b['owners'][p]==owner,(rid,p,b['owners'].get(p),owner)
  b['owners'][p]=owner
  if p not in b['terms']:b['terms'].append(p)
 notes.setdefault(rid,[]).append(basis+' Owner '+owner+' for: '+names+'.')
def root(rid,owner,basis):bs[rid]['target_owner']=owner;notes.setdefault(rid,[]).append(basis)
def edge(rid,p,owner=None):
 b=bs[rid];domains=[str(x).removeprefix(str(N)) for x in s.graph.objects(N[p],RDFS.domain)];ranges=[str(x).removeprefix(str(N)) for x in s.graph.objects(N[p],RDFS.range) if str(x).startswith(str(N))];assert len(ranges)==1,(rid,p,ranges)
 if owner is None:
  assert len(domains)==1,(rid,p,domains);owner=domains[0]
 assert any(s.subtype(N[owner],N[d]) for d in domains),(rid,p,owner,domains)
 props(rid,owner,p,'Existing locked relationship domain/range; association declaration only, no existence, cardinality or compliance assertion.')
 e=dict(fromOwner=owner,toOwner=ranges[0],via=p)
 if e not in b['model_paths']:b['model_paths'].append(e)

def shared(ids,p,owner,basis):
 for rid in ids.split():props(rid,owner,p,basis)
shared('I2-008','polarClass','ship','I2.3.1 describes the Polar Class of the vessel; existing positive ship owner in I2-010/011/048, not a fallback domain inference.')
shared('IMO-037','constructionDate shipCategory','ship','Polar Code 4.3.2.1 applies construction date and ship category to the ship; loading-condition results remain qualified records.')
shared('IMO-049','shipCategory shipIceStrengthened','ship','Polar Code 6.3.3 class/ice-strengthened selectors concern the ship; scantling approval remains on component approval records.')
shared('IMO-040','iceAccretionLikely','ship','Polar Code 5.3.1 describes the vessel operating environment; hatch/door means stay on individual items.')
shared('IMO-066','shipExposedToIceAccretion','ship','Polar Code 8.3.1.1 activation concerns the ship; individual protected items remain qualified.')
shared('IMO-072','extendedDarknessOperation','ship','Polar Code 8.3.3.2 intended darkness operation concerns the ship; searchlight assignments stay per lifeboat.')
shared('IMO-097 IMO-098','shipOperatesInLowAirTemperature','ship','Polar Code 10.3.2 intended low-temperature operation concerns the ship; communication equipment remains per craft.')
shared('TRF-063','propellerCount','ship','TRAFICOM 4.8 propeller count is a ship configuration attribute; side-propeller strengthening envelopes remain individual.')
shared('TRF-066 TRF-069 TRF-133','iceClass','ship','TRAFICOM named ice-class selector is a ship classification; lookup-case iceClass entries are not copied as ownership authority.')
# Qualified aliases retain their own IRIs and datatypes. No equality/coercion is asserted.
for rid,owner,names,basis in [
 ('I2-031','structuralMember','frameProfileType plasticCollapseMechanism','I2.6.1 member profile/collapse mechanism are descriptions of the local member.'),
 ('I2-031','loadCase','combinedShearBendingEffect patchLoad','I2.6.1 applied patch/shear-bending condition belongs to the declared member load case.'),
 ('I2-034','structuralMember','frameProfileType plasticCollapseMechanism plasticStrength','I2.7.1 profile and plastic strength/collapse describe the longitudinal local member.'),
 ('I2-034','loadCase','combinedShearBendingEffect','I2.7.1 combined effect is a declared member load-case attribute.'),
 ('I2-040','structuralMember','yieldStrength','I2.9.1 web slenderness and yield strength concern the same structural member; no formula or conversion inserted.'),
 ('I2-062','structuralMember','directCalculationUsed','I2.17.2 calculation-use claim describes each load-carrying member forming the grillage.'),
 ('I2-065','calculationCase','bucklingResponse fractureMargin majorBucklingMargin nonlinearCalculationMethod permanentDeformation plasticDeformation yieldingMargin','I2.17.6 records the response and acceptance evidence of the supplied nonlinear analysis case, not assumed acceptable margins.'),
 ('I2-051','calculationCase','designVerticalIceShearForce hullGirderPosition longitudinalDistributionFactor','I2.13.3.1 varies shear/distribution with position and direction; these are per-position calculation-case records.'),
 ('I2-052','calculationCase','interpolatedValue interpolationInput','I2.13.3.1 interpolation input/result text is a case descriptor; no numerical equivalence to the typed result predicate is declared.'),
 ('I2-054','ship','stemAngle','I2.13.4.1 uses the vessel stem geometry alongside already ship-owned FIB and LUI inputs; position-specific outputs remain cases.'),
 ('IMO-017','polarShipCertificateForm','endorsementDates polarCertificateValidityDates surveyDates','Polar Code 1.3.6 these date fields describe the Polar Ship Certificate, whose existing hasPolarShipCertificate range is polarShipCertificateForm. SOLAS dates remain separate schedule records.'),
 ('IMO-017','ship','polarCertificateSupplementPresent','Polar Code 1.3.6 supplement-presence claim concerns this ship certificate package; the actual supplement and equipment remain linked records.'),
 ('IMO-040','relevantHatchOrDoorItem','relevantHatchOrDoor iceOrSnowRemovalOrPreventionMeans','Polar Code 5.3.1 these descriptors identify the individual hatch/door and its means; string descriptors are not equated with object relationships.'),
 ('IMO-043','machineryInstallationItem','machineryInstallation','Polar Code 6.3.1.1 installation descriptor belongs to the individual machinery installation.'),
 ('IMO-043','evidenceArtifact','hazardProtectionCoverage','Polar Code 6.3.1.1 the existing hasHazardProtectionEvidence link identifies an evidence artifact; coverage is a supplied evidence claim, not automatically sufficient.'),
 ('IMO-047','essentialEngine','combustionAirTemperature combustionAirTemperatureControlPresent manufacturerMaxAirTemperature manufacturerMinAirTemperature','Polar Code 6.3.2.2 air condition and corresponding manufacturer reference limits describe each essential engine, not a shared vessel temperature.'),
 ('IMO-049','machineryComponent','machineryComponentType','Polar Code 6.3.3 identifies the individual component whose scantling approval is supplied.'),
 ('IMO-051','localControlItem','continuouslyAccessible freezingSnowIceProtectionPresent localControl','Polar Code 7.2.1.2 protection/accessibility describes each local control; legacy strings/booleans keep their own encodings.'),
 ('IMO-052','requiredAccessItem','requiredAccess iceOrSnowRemovalOrPreventionMeans','Polar Code 7.2.1.4 access descriptor and means describe each required access item.'),
 ('IMO-053','extinguishingMediumItem','extinguishingMedium intendedOperationCompatibilityStatus','Polar Code 7.2.1.5 compatibility describes each medium, with no truth or operating condition assumed.'),
 ('IMO-058','exposedFireMainSectionItem','drainageMeansPresent exposedFireMainSection isolationCapability','Polar Code 7.3.2.2 isolation/drainage apply to each exposed fire-main section.'),
 ('IMO-059','physicalStorageLocation','storageLocation storageLocationTemperatureClass','Polar Code 7.3.2.3 location descriptors concern the actual storage record; string classifications are not equated to controlled IRIs.'),
 ('IMO-059','firefighterOutfitItem','firefighterOutfit','Polar Code 7.3.2.3 outfit descriptor concerns the stored item.'),
 ('IMO-066','protectedItem','iceOrSnowRemovalOrPreventionMeans protectedLocationOrEquipment','Polar Code 8.3.1.1 means/location descriptors concern each protected item category.'),
 ('IMO-070','personalSurvivalEquipmentAssignment','assignedImmersionSuit assignedThermalProtectiveAid sizeCompatibilityStatus','Polar Code 8.3.3.1.1 size compatibility concerns the person-equipment assignment, not the ship or all suits collectively.'),
 ('IMO-070','ship','personOnBoard shipType','Polar Code 8.3.3.1.1 the existing scalar count/type are vessel descriptors; individual assignments remain modeled separately.'),
 ('IMO-072','lifeboat','assignedSearchlight','Polar Code 8.3.3.2 legacy assignment descriptor belongs to its lifeboat, while actual equipment remains linked by hasAssignedSearchlight.'),
 ('IMO-097','lifeboat','distressAlertDeviceCount locationSignalDeviceCount onSceneTransmitReceiveDeviceCount releasedRescueBoatOrLifeboat','Polar Code 10.3.2.1 counts/release status describe each required rescue boat or lifeboat. No count or release truth assumed.'),
 ('IMO-098','otherSurvivalCraft','locationSignalDeviceCount onSceneTransmitReceiveDeviceCount','Polar Code 10.3.2.2 device counts describe each other survival craft.'),
 ('IMO-104','crewMember','assignedDuties','Polar Code 12.3.4 legacy duties descriptor belongs to the crew member; actual duty and item records remain separate.'),
 ('IMO-104','assignedDuty','relevantPolarWaterOperationalManualProcedureOrEquipment','Polar Code 12.3.4 the relevant procedure/equipment descriptor is scoped to an assigned duty.'),
 ('IMO-104','familiarizationRecord','polarWaterOperationalManualFamiliarizationStatus','Polar Code 12.3.4 familiarization status describes the record linking a crew member and manual item; no familiarity fact is assumed.'),
 ('TRF-063','sidePropellerStrengtheningEnvelope','framingIceStrengtheningExtent shellIceStrengtheningExtent','TRAFICOM 4.8 strengthening extents describe each existing side-propeller envelope, not an inferred whole-ship extent.'),
 ('TRF-069','designCondition','maximumIceTorque pitchType propellerType','TRAFICOM 6.1 operating/propeller selectors are attributes of the supplied design condition; excluded scenarios remain source questions.'),
 ('TRF-070','designCondition','extremeLoad localIcePressure propellerIceInteractionLoad serviceLife thrusterBodyIceInteractionLoad thrusterBodyLocalStrength thrusterType','TRAFICOM 6.1 these are supplied load/capacity and configuration descriptions of the existing design-condition record. No capacity/demand relation is encoded.'),
 ('TRF-076','ship','bladeLoadCaseCoverage propellerReversingCapability propellerType','TRAFICOM 6.5.1.3 these vessel-design propeller configuration/coverage descriptors accompany existing blade-load-case records; no case list is inserted into mappings.'),
 ('TRF-077','ship','bladeIceLoad iceLoadCycleCount loadSpectrumShapeParameter propellerType','TRAFICOM 6.5.1.8 these descriptors are retained on the existing scalar propeller design-spectrum record alongside its already bound distribution operands.'),
 ('TRF-082','ship','hydrodynamicBollardThrust','TRAFICOM 6.5.2.2 supplied propeller design thrust belongs with the existing vessel design inputs; no table result is supplied.'),
 ('TRF-083','ship','propellerRotationalSpeedAtMaximumContinuousRatingBollard rotationalSpeedKnown','TRAFICOM 6.5.3.1 these are descriptors of the existing vessel propeller-design input record, not an assumed known speed.'),
 ('TRF-085','ship','propellerDiameter propellerRotationalSpeedAtMaximumContinuousRatingBollard','TRAFICOM 6.5.3.2 these share the existing vessel propeller design-record operands; no fallback speed is calculated.'),
 ('TRF-088','ship','maximumEngineTorque','TRAFICOM 6.5.3.3 supplied maximum engine torque shares the existing scalar drivetrain design record; no table-derived torque inserted.'),
 ('TRF-091','iceMillingSequenceCase','propellerIceMillingLoadSequence propulsionLineStrengthEvaluation stallingAnalysisPurpose','TRAFICOM 6.5.3.4 descriptors identify the existing milling sequence/purpose case; no admissible load sequence or purpose truth supplied.'),
 ('TRF-101','loadCase','bladeFailureStatus bladeFailureUltimateLoad bladeReferenceStrength1 bladeTipOffset','TRAFICOM 6.5.4.1 failure load/strength/offset belong to the declared blade-failure load case; existing geometry inputs remain separate. No equation result or failure threshold inserted.'),
 ('TRF-101','ship','propellerDiameter','TRAFICOM 6.5.4.1 diameter remains with the already declared vessel blade-design geometry inputs.'),
 ('TRF-104','propellerShaftLineComponent','propellerBladeLoss pyramidStrengthPrinciple shaftLineComponentDamage','TRAFICOM 6.6.1 damage/principle descriptors refer to each shaft-line component under the blade-loss scenario; no damage outcome assumed.'),
 ('TRF-108','ship','propellerBladeMaterialProperty stressLifeCurveType twoSlopeSnCurveUsed','TRAFICOM 6.6.2.3 legacy descriptors remain on the existing scalar material/curve-selection design record; strings are not equated to curve IRIs.'),
 ('TRF-113','loadCase','bladeLossLoad bladePlasticBending propellerBladeOrientation','TRAFICOM 6.6.5.1 blade-loss load/orientation describe the load case; the supplied design evidence remains a separate artifact.'),
 ('TRF-114','thrusterIceImpactLoadCase','equivalentImpactSphereRadius iceOperatingSpeed','TRAFICOM 6.6.5.2 equivalent contact radius and selected speed describe each impact case; no geometric equivalence, load or radius value is assumed.'),
 ('TRF-116','ship','equivalentImpactSphereRadius nonHemisphericalImpactArea','TRAFICOM 6.6.5.2 equivalent radius/contact descriptor shares the existing scalar contact-design record; no radius estimate inserted.'),
 ('TRF-118','shipComponent','localStressConcentration nominalVonMisesStress repairRequired thrusterExtremeLoad thrusterOperability yieldSafetyFactor','TRAFICOM 6.6.5.4 component stress/operability descriptors stay on the assessed component linked from its assessment; no acceptable safety margin or compliance outcome assumed.'),
 ('TRF-120','calculationCase','damping thrusterNaturalFrequency waterAddedMass','TRAFICOM 6.6.5.5 frequency, damping and added mass describe the direction-specific frequency calculation case, while attachment stiffness remains a thruster-body reference.'),
]:props(rid,owner,names,basis)
# Generic positive relationship restoration: an existing declared property owner
# plus the unique locked class range supplies a path, not an obligation.
for rid in list(notes):
 for p in list(bs[rid]['owners']):
  if (N[p],RDF.type,OWL.ObjectProperty) not in s.graph:continue
  rs=[str(x).removeprefix(str(N)) for x in s.graph.objects(N[p],RDFS.range) if str(x).startswith(str(N))]
  if len(rs)!=1:continue
  if rs[0] in set(bs[rid]['owners'].values()) or any(e['fromOwner']==rs[0] for e in bs[rid]['model_paths']):edge(rid,p,bs[rid]['owners'][p])
# Restore missing associations needed by existing owners, with unchanged IRIs.
for rid,ps in {
 'I2-017':['hasTableLookupCase'], 'I2-018':['hasIceLoadPatch'],
 'I2-050':['hasTableLookupCase'], 'I2-064':['hasEffectiveMemberCrossSection'],
 'IMO-043':['hasHazardProtectionEvidence','hasAssociatedEquipment'], 'IMO-047':['hasEssentialEngine'],
 'IMO-052':['hasRequiredAccessItem'], 'IMO-059':['hasFirefighterOutfit'],
 'IMO-104':['hasRelevantPolarWaterOperationalManualItem'],
 'TRF-111':['hasPropellerShaftLineComponent'], 'TRF-113':['hasLoadCase'],
}.items():
 for p in ps:edge(rid,p)
# Additional record owners for simple, explicit existing component subjects.
for rid,owner,ps in [
 ('IMO-041','relevantHatchOrDoorItem','hydraulicFluidFreezingOrViscosityControlPresent openingActuationType'),
 ('IMO-050','fireSafetyComponent','fireSafetyComponentExposed iceAndSnowProtectionPresent'),
 ('IMO-055','equipmentItem','continuouslyAccessible iceAccretionProtectionPresent valveExposed valveType'),
 ('IMO-084','navigationEquipmentItem','requiredSensorProjectsBelowHull sensorIceProtectionPresent'),
 ('IMO26-010','navigationEquipmentItem','requiredSensorProjectsBelowHull sensorIceProtectionPresent'),
]:
 props(rid,owner,ps,'The supplied clause addresses this individual equipment/closing-device record; this is an explicit qualified research representation, not an assertion that the vessel has a single item or that protection is present.')
 root(rid,owner,'Assess the complete supplied class population of the source subject. No missing type or item is manufactured in evaluation inputs.')
# Keep the standalone member criterion on the source subject; do not default to ship.
for rid in ['I2-040','I2-062']:root(rid,'structuralMember','Source subject is the individual structural member. Parent records, if needed, remain contextual associations.')
# Frame structural and local-load operands: per-member values remain distinct.
for rid in ['I2-022','I2-023']:
 props(rid,'plating','averageIcePressure loadPatchHeight peakPressureFactor yieldStrength','I2.4.2 these supplied local load/material operands are associated with the plating calculation subject; support-member geometry stays on the declared supporting member. This specifies placement, not an equation.')
 if rid=='I2-023':props(rid,'structuralMember','frameSpan','I2.4.2 span describes the already linked supporting frame/member.')
 props(rid,'structuralMember','hullAreaFactor','I2.4.2 this scalar selected factor describes the linked supporting-member design input; no factor value or equality to another predicate is asserted.')
for rid in ['I2-032','I2-035']:
 props(rid,'structuralMember','averageIcePressure frameSpan hullAreaFactor loadPatchHeight peakPressureFactor shearArea yieldStrength'+(' span' if rid=='I2-032' else ''),'I2.6.2/I2.7.2 these are per-local-member calculation operands and effective shear-area descriptors. A generic property can be placed on this declared calculation subject without making it equivalent to another predicate; no computed values or formula supplied.')
 root(rid,'structuralMember','Source criterion assesses a complete supplied local-member population, not a guessed vessel-level scalar.')
# Nonlinear/linear local material reference: preserve existing material-bearing subject.
props('I2-064','structuralMember','yieldStrength','I2.17.5 material yield reference belongs to the assessed member; web/flange stresses remain on their respective declared child records.')
# Ship stem geometry and table-factor connectivity do not depend on a score.
props('I2-050','ship','stemAngle','I2.13.2.1 stem geometry describes the vessel alongside already declared bow-force/length inputs; class factors remain table lookup records.')
root('I2-050','ship','Vessel bow-force design record with explicitly linked class-factor lookups.')
# Polluted legacy descriptor names retain independent datatypes and no equivalence.
props('IMO-071','ship','immersionSuitRequired immersionSuitType','Polar Code 8.3.3.1.2 the existing aggregate suit-type classification record is already explicitly ship-owned; legacy requirement/type descriptors use that same declared research record. Individual suit inventory completeness is not certified.')
# Whole-vessel operation/discharge selectors accompany existing qualified distance records.
for rid,names in {
 'IMO-117':'marpolAnnexIvRegulation11Point1Point2DischargeComplianceStatus marpolAnnexIvRegulation9Point1Point1Or9Point2Point1CertificationStatus marpolCertificationStatus marpolDischargeStatus sewageDischargeUsesTreatmentPlant sewageTreatmentPlantApprovalStatus',
 'IMO-123':'adequateReceptionFacilitiesAvailable departureAndDestinationWithinArctic harmfulSubstancePresent nearbyIceConcentration residueNotRecoverableByCommonMethods routeRemainsWithinArctic shipEnRoute',
}.items():props(rid,'ship',names,'The source provision describes the represented vessel discharge operation and supplied approval/compliance claims. External MARPOL criteria and authenticity remain unresolved; no claim is assumed true. Distance observations remain linked records.')
# Save only after all declarations pass syntax/schema checks.
for rid,b in bs.items():
 if b==before[rid]:continue
 for p in b['owners']:assert str(N[p]) in s.terms,(rid,p)
 for owner in set(b['owners'].values()):assert (N[owner],RDF.type,OWL.Class) in s.graph or any(s.graph.subjects(RDFS.range,N[owner])) or any(s.graph.subjects(RDFS.domain,N[owner])),(rid,owner)
 events.append(dict(requirement_id=rid,source=dict(document=s.requirements[rid]['source'],clause=s.requirements[rid]['clause'],text=s.requirements[rid]['text']),basis=notes.get(rid,[]),before=before[rid],after=b))
path.write_text(json.dumps(data,indent=2)+'\n');(W/'MAPPING_RESOLUTION_LEDGER.json').write_text(json.dumps(dict(changes=events,roles={r:' '.join(n) for r,n in notes.items()},ontology_unchanged=True,evaluation_labels_inputs_candidates_or_scores_used=False,regulatory_results_or_thresholds_added=False),indent=2)+'\n');print('Explicit mapping changes:',len(events),'requirements')
