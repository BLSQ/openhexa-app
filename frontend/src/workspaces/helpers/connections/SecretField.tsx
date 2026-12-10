import Field from "core/components/forms/Field/Field";
import Textarea from "core/components/forms/Textarea/Textarea";
import { FormInstance } from "core/hooks/useForm";
import { useTranslation } from "next-i18next";
import { ConnectionForm } from "./utils";

type SecretFieldProps = {
  form: FormInstance<ConnectionForm>;
  name: string;
  label: string;
  help?: string;
  placeholder?: string;
  required?: boolean;
  multiline?: boolean;
  className?: string;
  // The API never returns secrets: when editing, an empty input keeps the stored value.
  editing?: boolean;
};

const SecretField = ({
  form,
  name,
  required,
  placeholder,
  multiline,
  editing,
  ...props
}: SecretFieldProps) => {
  const { t } = useTranslation();
  const inputProps = {
    name,
    value: form.formData[name] ?? "",
    onChange: form.handleInputChange,
    required: required && !editing,
    placeholder: editing
      ? t("Leave empty to keep the current value")
      : placeholder,
  };

  return multiline ? (
    <Field
      {...props}
      name={name}
      required={inputProps.required}
      showOptional={!editing}
    >
      <Textarea {...inputProps} />
    </Field>
  ) : (
    <Field {...props} {...inputProps} showOptional={!editing} fullWidth />
  );
};

export default SecretField;
