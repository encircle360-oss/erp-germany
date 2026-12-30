"""The USt-IdNr. of validate("vat_id"): German numbers and those of the other member states of the EU, with the
plausibility rule, the structure per member state and the German check digit.

The fixture eu_mitgliedstaaten.json is the BZSt's list of member states for the confirmation,
https://api.evatr.vies.bzst.de/v1/info/eu_mitgliedstaaten, retrieved on 20 November 2026."""

import json
from pathlib import Path

import pytest

from erp_germany import tax_ids

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Made-up numbers with the structure the BZSt's Merkblatt gives each member state, and without it.
FITTING = {
	"AT": ("ATU12345678",),
	"BE": ("BE0123456789",),
	"BG": ("BG123456789", "BG1234567890"),
	"CY": ("CY12345678X",),
	"CZ": ("CZ12345678", "CZ123456789", "CZ1234567890"),
	"DK": ("DK12345678",),
	"EE": ("EE123456789",),
	"EL": ("EL123456789",),
	"ES": ("ESA1234567B", "ES12345678Z", "ESX12345678", "ES123456789"),
	"FI": ("FI12345678",),
	"FR": ("FR12345678901", "FRAB123456789", "FR1A123456789", "FRA1123456789"),
	"HR": ("HR12345678901",),
	"HU": ("HU12345678",),
	"IE": ("IE1234567A", "IE1A23456B", "IE1234567WA"),
	"IT": ("IT12345678901",),
	"LT": ("LT123456789", "LT123456789012"),
	"LU": ("LU12345678",),
	"LV": ("LV12345678901",),
	"MT": ("MT12345678",),
	"NL": ("NL123456789B01", "NL12345678+*AB"),
	"PL": ("PL1234567890",),
	"PT": ("PT123456789",),
	"RO": ("RO12345", "RO1234567890"),
	"SE": ("SE123456789001",),
	"SI": ("SI12345678",),
	"SK": ("SK1234567890",),
	"XI": ("XI123456789", "XI123456789012", "XIGD123", "XIHA123"),
}
NOT_FITTING = {
	"AT": ("ATU1234567", "AT123456789", "ATX12345678"),
	"BE": ("BE123456789",),
	"BG": ("BG12345678", "BG12345678901"),
	"CY": ("CY123456789",),
	"CZ": ("CZ1234567", "CZ12345678901"),
	"DK": ("DK1234567X",),
	"EE": ("EE12345678",),
	"EL": ("EL12345678",),
	"ES": ("ES1234567", "ES12A456789"),
	"FI": ("FI1234567",),
	"FR": ("FR1234567890", "FR12A45678901"),
	"HR": ("HR1234567890",),
	"HU": ("HU1234567",),
	"IE": ("IE12345678", "IE1234567XA", "IE1234567AJ"),
	"IT": ("IT1234567890",),
	"LT": ("LT1234567890",),
	"LU": ("LU1234567",),
	"LV": ("LV1234567890",),
	"MT": ("MT1234567",),
	"NL": ("NL123456789B0",),
	"PL": ("PL123456789",),
	"PT": ("PT12345678",),
	"RO": ("RO01234", "RO12345678901"),
	"SE": ("SE123456789012",),
	"SI": ("SI1234567",),
	"SK": ("SK123456789",),
	"XI": ("XI12345678", "XIGD1234", "XIAB123"),
}


def codes(value) -> list[tuple[str, str]]:
	return [(finding.code, finding.severity) for finding in tax_ids.validate("vat_id", value)]


class TestNormalize:
	def test_keeps_letters_digits_plus_and_star_in_capitals(self):
		assert tax_ids.normalize_vat_id(" atu 123.456-78 ") == "ATU12345678"
		assert tax_ids.normalize_vat_id("nl 1234.56.789.b01") == "NL123456789B01"
		assert tax_ids.normalize_vat_id("NL12345678+*ab") == "NL12345678+*AB"

	def test_drops_every_other_character(self):
		assert tax_ids.normalize_vat_id("FR/12_345\t678,901;ü") == "FR12345678901"
		assert tax_ids.normalize_vat_id(" .-/ ") == ""

	@pytest.mark.parametrize("value", [None, 12345678, b"ATU12345678"])
	def test_refuses_what_is_not_text(self, value):
		with pytest.raises(TypeError):
			tax_ids.normalize_vat_id(value)

	def test_the_finding_names_the_normalized_number(self):
		(finding,) = tax_ids.validate("vat_id", "at u 123 456 7")
		assert finding.value == "ATU1234567"


class TestMemberStates:
	def test_are_those_of_the_bzst_without_germany(self):
		listed = json.loads((FIXTURES / "eu_mitgliedstaaten.json").read_text(encoding="utf-8"))
		names = {entry["alpha2"]: entry["name"] for entry in listed if entry["alpha2"] != "DE"}
		assert {code: state.name for code, state in tax_ids.MEMBER_STATES.items()} == names
		assert list(tax_ids.MEMBER_STATES) == sorted(names)

	def test_greece_is_el_and_northern_ireland_xi(self):
		assert tax_ids.MEMBER_STATES["EL"].name == "Griechenland"
		assert tax_ids.MEMBER_STATES["XI"].name == "Nordirland"
		assert "GR" not in tax_ids.MEMBER_STATES

	def test_each_code_is_its_key(self):
		assert all(state.code == code for code, state in tax_ids.MEMBER_STATES.items())

	def test_every_member_state_has_examples(self):
		assert set(FITTING) == set(tax_ids.MEMBER_STATES) == set(NOT_FITTING)


class TestPlausibility:
	def test_the_lengths_are_those_eric_enforces_for_a_zm_line(self):
		assert (tax_ids.VAT_MIN_LENGTH, tax_ids.VAT_MAX_LENGTH) == (7, 14)

	def test_accepts_a_number_of_every_other_member_state(self):
		for numbers in FITTING.values():
			for number in numbers:
				assert codes(number) == [], number

	def test_accepts_a_number_written_with_blanks_and_dots_in_small_letters(self):
		assert codes("atu 123 456 78") == []
		assert codes("BE 0123.456.789") == []

	def test_a_british_number_points_to_xi_and_a_greek_one_with_gr_to_el(self):
		assert codes("GB123456789") == [("vat_id.gb", "warning")]
		assert codes("GR123456789") == [("vat_id.gr", "warning")]

	@pytest.mark.parametrize("number", ["US123456789", "CHE123456789", "MC12345678901", "NO123456789"])
	def test_a_country_code_outside_the_member_states(self, number):
		assert codes(number) == [("vat_id.outside_eu", "warning")]

	@pytest.mark.parametrize("number", ["123456789", "A12345678", "1ATU12345678"])
	def test_a_number_without_a_country_code_of_two_letters(self, number):
		assert codes(number) == [("vat_id.country_code", "blocking")]

	def test_needs_seven_to_fourteen_characters(self):
		assert codes("ATU1234") == [("vat_id.structure", "warning")]
		assert codes("NL123456789B01") == []
		assert codes("ATU123") == [("vat_id.length", "blocking")]
		assert codes("NL123456789B012") == [("vat_id.length", "blocking")]
		assert codes("AT U123") == [("vat_id.length", "blocking")]

	@pytest.mark.parametrize("value", [None, "", "   ", "-./", 12345678])
	def test_a_missing_number(self, value):
		assert codes(value) == [("vat_id.missing", "blocking")]


class TestStructure:
	def test_a_number_without_the_structure_of_its_member_state_is_a_warning(self):
		for numbers in NOT_FITTING.values():
			for number in numbers:
				assert codes(number) == [("vat_id.structure", "warning")], number

	def test_reads_the_number_as_normalize_does(self):
		assert codes("atu 123 456 78") == []
		assert codes("at u 123 456 7") == [("vat_id.structure", "warning")]
		assert "„U“" in tax_ids.MEMBER_STATES["AT"].structure

	def test_a_romanian_number_filled_up_with_zeros_gets_the_warning_of_the_merkblatt(self):
		assert codes("RO01234") == [("vat_id.structure", "warning")]
		assert "nicht mit 0 beginnend" in tax_ids.MEMBER_STATES["RO"].structure


class TestGermanNumbers:
	def test_is_de_and_nine_digits(self):
		assert codes("DE123456788") == []
		assert codes("de 123 456 788") == []

	@pytest.mark.parametrize("value", ["DE12345678", "DE1234567890", "DEU12345678", "DE12345"])
	def test_anything_else_with_de(self, value):
		assert codes(value) == [("vat_id.form", "blocking")]

	def test_the_check_digit_of_the_first_eight(self):
		assert [
			tax_ids.mod_11_10(first) for first in ("11111112", "12345678", "98765432", "81234567", "31355133")
		] == [
			5,
			8,
			8,
			3,
			0,
		]

	@pytest.mark.parametrize(
		"value",
		[
			"DE111111125",
			"de 123 456 788",
			"DE987654328",
			"DE123456788",
			"DE554367942",
			"DE100000008",
			"DE999999995",
			"DE123456704",
			"DE314159262",
			"DE271828180",
		],
	)
	def test_takes_the_check_digit_eric_takes(self, value):
		assert codes(value) == []

	@pytest.mark.parametrize("value", ["DE123456789", "DE554367941", "DE271828181"])
	def test_a_wrong_check_digit_is_a_warning(self, value):
		assert codes(value) == [("vat_id.check_digit", "warning")]

	@pytest.mark.parametrize("value", ["DE011111111", "DE000000003", "DE000000000"])
	def test_a_german_number_does_not_begin_with_0(self, value):
		assert codes(value) == [("vat_id.leading_zero", "blocking")]

	def test_a_w_idnr_may_begin_with_0(self):
		assert tax_ids.validate("economic_id", "DE000000003") == []
