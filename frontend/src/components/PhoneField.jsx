export default function PhoneField() {
  return <fieldset className="mb-4">
    <legend className="text-sm font-medium mb-1">Mobile number</legend>
    <div className="flex gap-2">
      <label className="w-28 shrink-0 text-xs text-gray-600">Country code
        <input aria-label="Country code" name="country_code" type="tel" autoComplete="tel-country-code" defaultValue="+91" pattern="\+[1-9][0-9]{0,3}" required className="w-full border rounded-lg p-3 mt-1 text-base text-gray-900" />
      </label>
      <label className="min-w-0 flex-1 text-xs text-gray-600">Phone number
        <input name="phone" type="tel" inputMode="tel" autoComplete="tel-national" placeholder="9876543210" required maxLength={24} className="w-full border rounded-lg p-3 mt-1 text-base text-gray-900" />
      </label>
    </div>
    <p className="text-xs text-gray-500 mt-2">India (+91) is selected. Enter your 10-digit mobile number.</p>
  </fieldset>;
}
